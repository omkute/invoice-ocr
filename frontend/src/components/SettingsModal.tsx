import { useState } from 'react';
import { X } from 'lucide-react';
import type { GeminiSettings } from '../types';

interface SettingsModalProps {
  initialSettings: GeminiSettings;
  serverKeyConfigured: boolean;
  onSave: (settings: GeminiSettings) => void;
  onClose: () => void;
}

export function SettingsModal({
  initialSettings,
  serverKeyConfigured,
  onSave,
  onClose,
}: SettingsModalProps) {
  const [apiKey, setApiKey] = useState(initialSettings.apiKey);
  const [model, setModel] = useState(initialSettings.model || 'gemini-2.5-flash');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSave({ apiKey: apiKey.trim(), model: model.trim() || 'gemini-2.5-flash' });
    onClose();
  };

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true">
      <div className="modal-card">
        <div className="modal-header">
          <h2>Extraction Engine Settings</h2>
          <button type="button" className="btn btn-sm" onClick={onClose} aria-label="Close">
            <X size={15} />
          </button>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="modal-body">
            <p style={{ margin: 0, fontSize: '0.86rem', color: 'var(--text-muted)' }}>
              Settings are stored only in your browser&apos;s localStorage. Leave the API key blank
              to use the server&apos;s <code>.env</code> key (currently{' '}
              <strong>{serverKeyConfigured ? 'configured' : 'not set'}</strong>) or local
              rule-based fallback parsing.
            </p>

            <div className="field-group">
              <label htmlFor="gemini-api-key">Google Gemini API Key (optional override)</label>
              <input
                id="gemini-api-key"
                type="password"
                className="input"
                placeholder="AIza..."
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
              />
            </div>

            <div className="field-group">
              <label htmlFor="gemini-model">Gemini Model</label>
              <select
                id="gemini-model"
                className="select"
                value={model}
                onChange={(e) => setModel(e.target.value)}
              >
                <option value="gemini-2.5-flash">gemini-2.5-flash (Recommended, fast)</option>
                <option value="gemini-2.5-pro">gemini-2.5-pro (Complex layouts)</option>
                <option value="gemini-2.0-flash">gemini-2.0-flash</option>
              </select>
            </div>
          </div>

          <div className="modal-footer">
            <button type="button" className="btn" onClick={onClose}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary">
              Save Settings
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
