import { useEffect, useMemo, useState } from 'react';
import {
  downloadExcelExport,
  extractPdf,
  fetchHealth,
  fetchPresetTemplates,
} from './api/client';
import { DataReviewPane } from './components/DataReviewPane';
import { HeaderBar } from './components/HeaderBar';
import { PdfPreviewPane } from './components/PdfPreviewPane';
import { SettingsModal } from './components/SettingsModal';
import { TemplateEditorModal } from './components/TemplateEditorModal';
import { UploadConfigPanel } from './components/UploadConfigPanel';
import {
  loadCustomTemplates,
  loadGeminiSettings,
  saveCustomTemplates,
  saveGeminiSettings,
} from './data/storage';
import type {
  ExportMode,
  ExtractResponse,
  GeminiSettings,
  HealthResponse,
  TemplateDefinition,
} from './types';

export default function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [presetTemplates, setPresetTemplates] = useState<TemplateDefinition[]>([]);
  const [customTemplates, setCustomTemplates] = useState<TemplateDefinition[]>(() =>
    loadCustomTemplates()
  );
  const [geminiSettings, setGeminiSettings] = useState<GeminiSettings>(() =>
    loadGeminiSettings()
  );

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [selectedTemplateId, setSelectedTemplateId] = useState('invoice');
  const [startPage, setStartPage] = useState('');
  const [endPage, setEndPage] = useState('');

  const [isExtracting, setIsExtracting] = useState(false);
  const [isExporting, setIsExporting] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');

  const [extraction, setExtraction] = useState<ExtractResponse | null>(null);
  const [editableTemplate, setEditableTemplate] = useState<TemplateDefinition | null>(null);
  const [summary, setSummary] = useState<Record<string, string | number>>({});
  const [lineItems, setLineItems] = useState<Array<Record<string, string | number>>>([]);
  const [exportMode, setExportMode] = useState<ExportMode>('multi_sheet');

  const [showSettings, setShowSettings] = useState(false);
  const [templateModalState, setTemplateModalState] = useState<{
    open: boolean;
    editing: TemplateDefinition | null;
  }>({ open: false, editing: null });

  useEffect(() => {
    fetchHealth().then(setHealth).catch(() => setHealth(null));
    fetchPresetTemplates()
      .then((presets) => {
        setPresetTemplates(presets);
        if (presets.length > 0 && !presets.some((p) => p.id === selectedTemplateId)) {
          setSelectedTemplateId(presets[0].id);
        }
      })
      .catch((err) => {
        setErrorMessage(
          err instanceof Error ? err.message : 'Failed to reach backend templates endpoint.'
        );
      });
  }, []);

  const allTemplates = useMemo(
    () => [...presetTemplates, ...customTemplates],
    [presetTemplates, customTemplates]
  );

  const selectedTemplate = useMemo(
    () => allTemplates.find((t) => t.id === selectedTemplateId) ?? allTemplates[0] ?? null,
    [allTemplates, selectedTemplateId]
  );

  const handleSaveSettings = (next: GeminiSettings) => {
    setGeminiSettings(next);
    saveGeminiSettings(next);
  };

  const handleSaveCustomTemplate = (tpl: TemplateDefinition) => {
    setCustomTemplates((prev) => {
      const exists = prev.some((item) => item.id === tpl.id);
      const next = exists ? prev.map((item) => (item.id === tpl.id ? tpl : item)) : [...prev, tpl];
      saveCustomTemplates(next);
      return next;
    });
    setSelectedTemplateId(tpl.id);
  };

  const handleDeleteSelectedTemplate = () => {
    if (!selectedTemplate || selectedTemplate.is_preset) return;
    setCustomTemplates((prev) => {
      const next = prev.filter((t) => t.id !== selectedTemplate.id);
      saveCustomTemplates(next);
      return next;
    });
    setSelectedTemplateId(presetTemplates[0]?.id ?? 'invoice');
  };

  const handleExtract = async () => {
    if (!selectedFile || !selectedTemplate) return;
    setErrorMessage('');
    setIsExtracting(true);

    const parsedStart = startPage.trim() ? Number(startPage) : undefined;
    const parsedEnd = endPage.trim() ? Number(endPage) : undefined;

    try {
      const result = await extractPdf({
        file: selectedFile,
        template: selectedTemplate,
        startPage: parsedStart,
        endPage: parsedEnd,
        geminiSettings,
      });
      setExtraction(result);
      setEditableTemplate(result.template_used);
      setSummary(result.summary);
      setLineItems(result.line_items);
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : 'Extraction failed.');
    } finally {
      setIsExtracting(false);
    }
  };

  const handleExport = async () => {
    if (!extraction || !editableTemplate) return;
    setErrorMessage('');
    setIsExporting(true);
    try {
      await downloadExcelExport({
        filename: extraction.filename,
        export_mode: exportMode,
        template: editableTemplate,
        summary,
        line_items: lineItems,
      });
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : 'Excel export failed.');
    } finally {
      setIsExporting(false);
    }
  };

  return (
    <div className="app-shell">
      <HeaderBar
        health={health}
        geminiSettings={geminiSettings}
        onOpenSettings={() => setShowSettings(true)}
      />

      <main className="main-container">
        <UploadConfigPanel
          selectedFile={selectedFile}
          templates={allTemplates}
          selectedTemplateId={selectedTemplate?.id ?? ''}
          startPage={startPage}
          endPage={endPage}
          isExtracting={isExtracting}
          onSelectFile={(file) => {
            setSelectedFile(file);
            setErrorMessage('');
          }}
          onSelectTemplateId={setSelectedTemplateId}
          onStartPageChange={setStartPage}
          onEndPageChange={setEndPage}
          onCreateTemplate={() => setTemplateModalState({ open: true, editing: null })}
          onEditSelectedTemplate={() =>
            setTemplateModalState({ open: true, editing: selectedTemplate })
          }
          onDeleteSelectedTemplate={handleDeleteSelectedTemplate}
          onExtract={handleExtract}
        />

        <div className="workspace-split">
          <PdfPreviewPane file={selectedFile} />
          <DataReviewPane
            extraction={extraction}
            template={editableTemplate}
            summary={summary}
            lineItems={lineItems}
            exportMode={exportMode}
            isExporting={isExporting}
            errorMessage={errorMessage}
            onChangeSummary={setSummary}
            onChangeLineItems={setLineItems}
            onChangeTemplate={setEditableTemplate}
            onChangeExportMode={setExportMode}
            onExport={handleExport}
          />
        </div>
      </main>

      {showSettings && (
        <SettingsModal
          initialSettings={geminiSettings}
          serverKeyConfigured={Boolean(health?.gemini_configured)}
          onSave={handleSaveSettings}
          onClose={() => setShowSettings(false)}
        />
      )}

      {templateModalState.open && (
        <TemplateEditorModal
          existingTemplate={templateModalState.editing}
          onSave={handleSaveCustomTemplate}
          onClose={() => setTemplateModalState({ open: false, editing: null })}
        />
      )}
    </div>
  );
}
