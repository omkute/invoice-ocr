import { useRef, useState } from 'react';
import { FileUp, Loader2, Pencil, Plus, ScanSearch, Trash2 } from 'lucide-react';
import type { TemplateDefinition } from '../types';

interface UploadConfigPanelProps {
  selectedFile: File | null;
  templates: TemplateDefinition[];
  selectedTemplateId: string;
  startPage: string;
  endPage: string;
  isExtracting: boolean;
  onSelectFile: (file: File) => void;
  onSelectTemplateId: (id: string) => void;
  onStartPageChange: (value: string) => void;
  onEndPageChange: (value: string) => void;
  onCreateTemplate: () => void;
  onEditSelectedTemplate: () => void;
  onDeleteSelectedTemplate: () => void;
  onExtract: () => void;
}

export function UploadConfigPanel({
  selectedFile,
  templates,
  selectedTemplateId,
  startPage,
  endPage,
  isExtracting,
  onSelectFile,
  onSelectTemplateId,
  onStartPageChange,
  onEndPageChange,
  onCreateTemplate,
  onEditSelectedTemplate,
  onDeleteSelectedTemplate,
  onExtract,
}: UploadConfigPanelProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);

  const selectedTemplate = templates.find((t) => t.id === selectedTemplateId);
  const isCustom = Boolean(selectedTemplate && !selectedTemplate.is_preset);

  const handleFiles = (files: FileList | null) => {
    const file = files?.[0];
    if (file && (file.type === 'application/pdf' || file.name.toLowerCase().endsWith('.pdf'))) {
      onSelectFile(file);
    }
  };

  return (
    <section className="card upload-panel">
      <div>
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,application/pdf"
          hidden
          onChange={(e) => handleFiles(e.target.files)}
        />
        <div
          className={`dropzone ${dragging ? 'active' : ''}`}
          role="button"
          tabIndex={0}
          onClick={() => inputRef.current?.click()}
          onKeyDown={(e) => {
            if (e.key === 'Enter' || e.key === ' ') inputRef.current?.click();
          }}
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            handleFiles(e.dataTransfer.files);
          }}
        >
          <FileUp size={22} color="var(--primary)" style={{ flexShrink: 0 }} />
          <div className="dropzone-info">
            <div className="dropzone-title">
              {selectedFile ? selectedFile.name : 'Drop a PDF here or click to browse'}
            </div>
            <div className="dropzone-sub">
              {selectedFile
                ? `${(selectedFile.size / 1024).toFixed(1)} KB · Ready to scan`
                : 'Single PDF upload · Scanned or digital PDFs supported'}
            </div>
          </div>
        </div>
      </div>

      <div className="config-grid">
        <div className="field-group">
          <label htmlFor="template-select">Excel Schema Template</label>
          <div className="template-row">
            <select
              id="template-select"
              className="select"
              value={selectedTemplateId}
              onChange={(e) => onSelectTemplateId(e.target.value)}
            >
              <optgroup label="Preset Templates">
                {templates
                  .filter((t) => t.is_preset)
                  .map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.name}
                    </option>
                  ))}
              </optgroup>
              {templates.some((t) => !t.is_preset) && (
                <optgroup label="My Custom Templates">
                  {templates
                    .filter((t) => !t.is_preset)
                    .map((t) => (
                      <option key={t.id} value={t.id}>
                        {t.name}
                      </option>
                    ))}
                </optgroup>
              )}
            </select>

            <button
              type="button"
              className="btn btn-sm"
              title="Create custom template"
              onClick={onCreateTemplate}
            >
              <Plus size={14} />
            </button>
            <button
              type="button"
              className="btn btn-sm"
              title={isCustom ? 'Edit custom template' : 'Duplicate & customize preset'}
              onClick={onEditSelectedTemplate}
            >
              <Pencil size={14} />
            </button>
            {isCustom && (
              <button
                type="button"
                className="btn btn-sm btn-danger"
                title="Delete custom template"
                onClick={onDeleteSelectedTemplate}
              >
                <Trash2 size={14} />
              </button>
            )}
          </div>
        </div>

        <div className="field-group">
          <label htmlFor="start-page">From Page</label>
          <input
            id="start-page"
            type="number"
            min={1}
            className="input"
            placeholder="All (1)"
            value={startPage}
            onChange={(e) => onStartPageChange(e.target.value)}
          />
        </div>

        <div className="field-group">
          <label htmlFor="end-page">To Page</label>
          <input
            id="end-page"
            type="number"
            min={1}
            className="input"
            placeholder="End"
            value={endPage}
            onChange={(e) => onEndPageChange(e.target.value)}
          />
        </div>
      </div>

      <button
        type="button"
        className="btn btn-primary"
        style={{ height: '40px', minWidth: '165px' }}
        disabled={!selectedFile || isExtracting}
        onClick={onExtract}
      >
        {isExtracting ? (
          <>
            <Loader2 size={16} className="spin" />
            Scanning PDF...
          </>
        ) : (
          <>
            <ScanSearch size={16} />
            Scan &amp; Extract
          </>
        )}
      </button>
    </section>
  );
}
