import { useState } from 'react';
import {
  AlertTriangle,
  Check,
  Copy,
  Download,
  FileSpreadsheet,
  Table2,
} from 'lucide-react';
import type { ExportMode, ExtractResponse, TemplateDefinition } from '../types';
import { EditableGrid } from './EditableGrid';

interface DataReviewPaneProps {
  extraction: ExtractResponse | null;
  template: TemplateDefinition | null;
  summary: Record<string, string | number>;
  lineItems: Array<Record<string, string | number>>;
  exportMode: ExportMode;
  isExporting: boolean;
  errorMessage: string;
  onChangeSummary: (summary: Record<string, string | number>) => void;
  onChangeLineItems: (items: Array<Record<string, string | number>>) => void;
  onChangeTemplate: (template: TemplateDefinition) => void;
  onChangeExportMode: (mode: ExportMode) => void;
  onExport: () => void;
}

type ReviewTab = 'structured' | 'markdown' | 'raw_tables';

export function DataReviewPane({
  extraction,
  template,
  summary,
  lineItems,
  exportMode,
  isExporting,
  errorMessage,
  onChangeSummary,
  onChangeLineItems,
  onChangeTemplate,
  onChangeExportMode,
  onExport,
}: DataReviewPaneProps) {
  const [activeTab, setActiveTab] = useState<ReviewTab>('structured');
  const [copiedMarkdown, setCopiedMarkdown] = useState(false);

  const handleCopyMarkdown = async () => {
    if (!extraction?.raw_markdown) return;
    await navigator.clipboard.writeText(extraction.raw_markdown);
    setCopiedMarkdown(true);
    setTimeout(() => setCopiedMarkdown(false), 1800);
  };

  const handleAddColumn = () => {
    if (!template) return;
    const label = window.prompt('New Excel column label:');
    if (!label || !label.trim()) return;
    const cleanLabel = label.trim();
    const baseKey =
      cleanLabel
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, '_')
        .replace(/^_+|_+$/g, '') || `col_${template.line_item_columns.length + 1}`;
    const existingKeys = new Set(template.line_item_columns.map((c) => c.key));
    let key = baseKey;
    let suffix = 2;
    while (existingKeys.has(key)) {
      key = `${baseKey}_${suffix++}`;
    }

    onChangeTemplate({
      ...template,
      line_item_columns: [
        ...template.line_item_columns,
        { key, label: cleanLabel, type: 'text' },
      ],
    });
    onChangeLineItems(lineItems.map((row) => ({ ...row, [key]: '' })));
  };

  return (
    <section className="card pane">
      <div className="pane-header">
        <div className="pane-title">
          <Table2 size={16} />
          Extracted Data Review
          {extraction && (
            <span
              className={`badge ${
                extraction.extraction_mode === 'gemini' ? 'badge-success' : 'badge-warning'
              }`}
            >
              {extraction.extraction_mode === 'gemini' ? 'Gemini AI' : 'Local Fallback'}
            </span>
          )}
        </div>

        {extraction && (
          <div className="tabs">
            <button
              type="button"
              className={`tab-btn ${activeTab === 'structured' ? 'active' : ''}`}
              onClick={() => setActiveTab('structured')}
            >
              Structured Data
            </button>
            <button
              type="button"
              className={`tab-btn ${activeTab === 'markdown' ? 'active' : ''}`}
              onClick={() => setActiveTab('markdown')}
            >
              Docling Markdown
            </button>
            <button
              type="button"
              className={`tab-btn ${activeTab === 'raw_tables' ? 'active' : ''}`}
              onClick={() => setActiveTab('raw_tables')}
            >
              Raw Tables ({extraction.raw_tables.length})
            </button>
          </div>
        )}
      </div>

      <div className="pane-body">
        {errorMessage && (
          <div className="alert alert-error">
            <AlertTriangle size={16} style={{ flexShrink: 0, marginTop: '2px' }} />
            <span>{errorMessage}</span>
          </div>
        )}

        {!extraction || !template ? (
          <div className="empty-state">
            <FileSpreadsheet size={38} strokeWidth={1.4} />
            <p style={{ margin: '0.75rem 0 0.2rem', fontWeight: 600 }}>
              Structured Output Appears Here
            </p>
            <p style={{ margin: 0, fontSize: '0.84rem', maxWidth: '400px' }}>
              Select a PDF and Excel template above, then click <strong>Scan &amp; Extract</strong>{' '}
              to inspect and edit fields before downloading <code>.xlsx</code>.
            </p>
          </div>
        ) : (
          <>
            {extraction.warnings.map((warning, idx) => (
              <div key={idx} className="alert alert-warning">
                <AlertTriangle size={16} style={{ flexShrink: 0, marginTop: '2px' }} />
                <span>{warning}</span>
              </div>
            ))}

            {activeTab === 'structured' && (
              <>
                <div className="section-header">
                  <h3>
                    Summary Fields ({template.name} · Pages {extraction.processed_pages[0]}–
                    {extraction.processed_pages[1]} of {extraction.page_count})
                  </h3>
                </div>

                <div className="summary-grid">
                  {template.header_fields.map((field) => (
                    <div key={field.key} className="field-group">
                      <label htmlFor={`sum-${field.key}`}>
                        {field.label} ({field.type})
                      </label>
                      <input
                        id={`sum-${field.key}`}
                        className="input"
                        value={String(summary[field.key] ?? '')}
                        onChange={(e) =>
                          onChangeSummary({ ...summary, [field.key]: e.target.value })
                        }
                      />
                    </div>
                  ))}
                </div>

                <EditableGrid
                  columns={template.line_item_columns}
                  rows={lineItems}
                  onChangeRows={onChangeLineItems}
                  onAddColumn={handleAddColumn}
                />
              </>
            )}

            {activeTab === 'markdown' && (
              <div>
                <div className="section-header">
                  <h3>Raw Docling Markdown Output</h3>
                  <button type="button" className="btn btn-sm" onClick={handleCopyMarkdown}>
                    {copiedMarkdown ? <Check size={14} /> : <Copy size={14} />}
                    {copiedMarkdown ? 'Copied' : 'Copy Markdown'}
                  </button>
                </div>
                <pre className="markdown-pre">
                  {extraction.raw_markdown || '(No Markdown text extracted from selected pages)'}
                </pre>
              </div>
            )}

            {activeTab === 'raw_tables' && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                {extraction.raw_tables.length === 0 ? (
                  <p style={{ color: 'var(--text-muted)', fontSize: '0.86rem' }}>
                    Docling did not detect explicit table structures on the selected pages.
                  </p>
                ) : (
                  extraction.raw_tables.map((table) => (
                    <div key={table.table_index}>
                      <div className="section-header">
                        <h3>
                          Detected Table #{table.table_index + 1} ({table.rows.length} rows)
                        </h3>
                      </div>
                      <div className="table-scroll">
                        <table className="data-table">
                          <thead>
                            <tr>
                              {table.columns.map((col, idx) => (
                                <th key={idx}>{col}</th>
                              ))}
                            </tr>
                          </thead>
                          <tbody>
                            {table.rows.map((row, rIdx) => (
                              <tr key={rIdx}>
                                {table.columns.map((_, cIdx) => (
                                  <td key={cIdx}>{row[cIdx] ?? ''}</td>
                                ))}
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  ))
                )}
              </div>
            )}
          </>
        )}
      </div>

      {extraction && template && (
        <div className="export-bar">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', flexWrap: 'wrap' }}>
            <label htmlFor="export-mode" style={{ fontSize: '0.84rem', fontWeight: 600 }}>
              Excel Layout:
            </label>
            <select
              id="export-mode"
              className="select"
              style={{ width: 'auto' }}
              value={exportMode}
              onChange={(e) => onChangeExportMode(e.target.value as ExportMode)}
            >
              <option value="multi_sheet">Multi-sheet (Summary + Line Items)</option>
              <option value="flat">Single flat sheet (All columns per row)</option>
            </select>
          </div>

          <button
            type="button"
            className="btn btn-success"
            disabled={isExporting}
            onClick={onExport}
          >
            <Download size={16} />
            {isExporting ? 'Generating .xlsx...' : 'Download Excel (.xlsx)'}
          </button>
        </div>
      )}
    </section>
  );
}
