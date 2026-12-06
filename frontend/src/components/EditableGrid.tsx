import { Plus, Trash2 } from 'lucide-react';
import type { FieldDefinition } from '../types';

interface EditableGridProps {
  columns: FieldDefinition[];
  rows: Array<Record<string, string | number>>;
  onChangeRows: (rows: Array<Record<string, string | number>>) => void;
  onAddColumn?: () => void;
}

export function EditableGrid({
  columns,
  rows,
  onChangeRows,
  onAddColumn,
}: EditableGridProps) {
  const handleCellChange = (rowIdx: number, key: string, value: string) => {
    const next = rows.map((row, idx) =>
      idx === rowIdx ? { ...row, [key]: value } : row
    );
    onChangeRows(next);
  };

  const handleAddRow = () => {
    const emptyRow: Record<string, string> = {};
    for (const col of columns) {
      emptyRow[col.key] = '';
    }
    onChangeRows([...rows, emptyRow]);
  };

  const handleDeleteRow = (rowIdx: number) => {
    onChangeRows(rows.filter((_, idx) => idx !== rowIdx));
  };

  return (
    <div>
      <div className="section-header">
        <h3>Line Items / Table Rows ({rows.length})</h3>
        <div style={{ display: 'flex', gap: '0.45rem' }}>
          {onAddColumn && (
            <button type="button" className="btn btn-sm" onClick={onAddColumn}>
              <Plus size={14} />
              Add Column
            </button>
          )}
          <button type="button" className="btn btn-sm" onClick={handleAddRow}>
            <Plus size={14} />
            Add Row
          </button>
        </div>
      </div>

      {columns.length === 0 ? (
        <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
          No table columns defined or detected. Click &ldquo;Add Column&rdquo; to start a table.
        </p>
      ) : (
        <div className="table-scroll">
          <table className="data-table">
            <thead>
              <tr>
                <th style={{ width: '40px' }}>#</th>
                {columns.map((col) => (
                  <th key={col.key}>
                    {col.label}
                    <span
                      style={{
                        marginLeft: '0.3rem',
                        fontSize: '0.7rem',
                        fontWeight: 500,
                        opacity: 0.7,
                      }}
                    >
                      ({col.type})
                    </span>
                  </th>
                ))}
                <th style={{ width: '54px' }}>Action</th>
              </tr>
            </thead>
            <tbody>
              {rows.length === 0 ? (
                <tr>
                  <td
                    colSpan={columns.length + 2}
                    style={{ textAlign: 'center', color: 'var(--text-muted)', padding: '1rem' }}
                  >
                    No rows extracted. Click &ldquo;Add Row&rdquo; to insert rows manually.
                  </td>
                </tr>
              ) : (
                rows.map((row, rowIdx) => (
                  <tr key={rowIdx}>
                    <td style={{ color: 'var(--text-muted)', textAlign: 'center' }}>
                      {rowIdx + 1}
                    </td>
                    {columns.map((col) => (
                      <td key={col.key}>
                        <input
                          className="cell-input"
                          value={String(row[col.key] ?? '')}
                          onChange={(e) => handleCellChange(rowIdx, col.key, e.target.value)}
                        />
                      </td>
                    ))}
                    <td style={{ textAlign: 'center' }}>
                      <button
                        type="button"
                        className="btn btn-sm btn-danger"
                        aria-label={`Delete row ${rowIdx + 1}`}
                        onClick={() => handleDeleteRow(rowIdx)}
                      >
                        <Trash2 size={13} />
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
