import { useState } from 'react';
import { Plus, Trash2, X } from 'lucide-react';
import type { FieldDefinition, FieldType, TemplateDefinition } from '../types';

interface TemplateEditorModalProps {
  existingTemplate?: TemplateDefinition | null;
  onSave: (template: TemplateDefinition) => void;
  onClose: () => void;
}

function toKey(label: string, fallback: string): string {
  const slug = label
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '_')
    .replace(/^_+|_+$/g, '');
  return slug || fallback;
}

export function TemplateEditorModal({
  existingTemplate,
  onSave,
  onClose,
}: TemplateEditorModalProps) {
  const [name, setName] = useState(existingTemplate?.name ?? '');
  const [description, setDescription] = useState(existingTemplate?.description ?? '');
  const [headerFields, setHeaderFields] = useState<FieldDefinition[]>(
    existingTemplate?.header_fields.length
      ? existingTemplate.header_fields
      : [{ key: 'document_number', label: 'Document Number', type: 'text' }]
  );
  const [lineColumns, setLineColumns] = useState<FieldDefinition[]>(
    existingTemplate?.line_item_columns ?? []
  );
  const [error, setError] = useState('');

  const updateField = (
    setter: React.Dispatch<React.SetStateAction<FieldDefinition[]>>,
    idx: number,
    patch: Partial<FieldDefinition>
  ) => {
    setter((prev) =>
      prev.map((item, i) => {
        if (i !== idx) return item;
        const next = { ...item, ...patch };
        if (patch.label !== undefined && (!item.key || item.key === toKey(item.label, ''))) {
          next.key = toKey(patch.label, `field_${idx + 1}`);
        }
        return next;
      })
    );
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmedName = name.trim();
    if (!trimmedName) {
      setError('Template name is required.');
      return;
    }

    const cleanHeaders = headerFields
      .filter((f) => f.label.trim())
      .map((f, idx) => ({
        key: f.key.trim() || toKey(f.label, `header_${idx + 1}`),
        label: f.label.trim(),
        type: f.type,
      }));

    const cleanLines = lineColumns
      .filter((f) => f.label.trim())
      .map((f, idx) => ({
        key: f.key.trim() || toKey(f.label, `col_${idx + 1}`),
        label: f.label.trim(),
        type: f.type,
      }));

    if (cleanHeaders.length === 0 && cleanLines.length === 0) {
      setError('Add at least one header field or line-item column.');
      return;
    }

    onSave({
      id: existingTemplate && !existingTemplate.is_preset
        ? existingTemplate.id
        : `custom_${Date.now()}`,
      name: trimmedName,
      description: description.trim() || 'Custom user-defined Excel schema',
      is_preset: false,
      header_fields: cleanHeaders,
      line_item_columns: cleanLines,
    });
    onClose();
  };

  const renderFieldList = (
    title: string,
    items: FieldDefinition[],
    setter: React.Dispatch<React.SetStateAction<FieldDefinition[]>>,
    addLabel: string
  ) => (
    <div>
      <div className="section-header">
        <h3>{title}</h3>
        <button
          type="button"
          className="btn btn-sm"
          onClick={() =>
            setter((prev) => [
              ...prev,
              {
                key: `field_${prev.length + 1}`,
                label: '',
                type: 'text',
              },
            ])
          }
        >
          <Plus size={14} />
          {addLabel}
        </button>
      </div>

      {items.length === 0 ? (
        <p style={{ margin: '0.25rem 0 0.5rem', fontSize: '0.82rem', color: 'var(--text-muted)' }}>
          None defined (if line-item columns are empty, tables are auto-detected).
        </p>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.45rem' }}>
          {items.map((field, idx) => (
            <div key={idx} className="field-builder-row">
              <input
                className="input"
                placeholder="Excel Column Label (e.g. Total)"
                value={field.label}
                onChange={(e) => updateField(setter, idx, { label: e.target.value })}
              />
              <input
                className="input"
                placeholder="key_name"
                value={field.key}
                onChange={(e) => updateField(setter, idx, { key: e.target.value })}
              />
              <select
                className="select"
                value={field.type}
                onChange={(e) =>
                  updateField(setter, idx, { type: e.target.value as FieldType })
                }
              >
                <option value="text">Text</option>
                <option value="number">Number</option>
                <option value="currency">Currency</option>
                <option value="date">Date</option>
              </select>
              <button
                type="button"
                className="btn btn-sm btn-danger"
                aria-label="Remove field"
                onClick={() => setter((prev) => prev.filter((_, i) => i !== idx))}
              >
                <Trash2 size={14} />
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true">
      <div className="modal-card">
        <div className="modal-header">
          <h2>
            {existingTemplate && !existingTemplate.is_preset
              ? 'Edit Custom Template'
              : 'Create Custom Excel Template'}
          </h2>
          <button type="button" className="btn btn-sm" onClick={onClose} aria-label="Close">
            <X size={15} />
          </button>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="modal-body">
            {error && <div className="alert alert-error">{error}</div>}

            <div className="field-group">
              <label htmlFor="tpl-name">Template Name</label>
              <input
                id="tpl-name"
                className="input"
                placeholder="e.g. Purchase Order"
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
            </div>

            <div className="field-group">
              <label htmlFor="tpl-desc">Description</label>
              <input
                id="tpl-desc"
                className="input"
                placeholder="Optional description of what fields this template captures"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
              />
            </div>

            {renderFieldList('Summary / Header Fields', headerFields, setHeaderFields, 'Add Field')}
            {renderFieldList(
              'Line Item / Table Columns',
              lineColumns,
              setLineColumns,
              'Add Column'
            )}
          </div>

          <div className="modal-footer">
            <button type="button" className="btn" onClick={onClose}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary">
              Save Template
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
