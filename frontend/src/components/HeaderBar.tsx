import { FileSpreadsheet, Settings, Sparkles } from 'lucide-react';
import type { GeminiSettings, HealthResponse } from '../types';

interface HeaderBarProps {
  health: HealthResponse | null;
  geminiSettings: GeminiSettings;
  onOpenSettings: () => void;
}

export function HeaderBar({
  health,
  geminiSettings,
  onOpenSettings,
}: HeaderBarProps) {
  const hasUiKey = geminiSettings.apiKey.trim().length > 0;
  const hasServerKey = Boolean(health?.gemini_configured);
  const geminiActive = hasUiKey || hasServerKey;

  return (
    <header className="topbar">
      <div className="brand">
        <div className="brand-icon">
          <FileSpreadsheet size={20} />
        </div>
        <div>
          <h1>DocuGrid OCR</h1>
          <p>Docling + Gemini PDF Scanner &rarr; Structured Excel</p>
        </div>
      </div>

      <div className="topbar-actions">
        <span className={`badge ${geminiActive ? 'badge-success' : 'badge-warning'}`}>
          <Sparkles size={13} />
          {geminiActive
            ? hasUiKey
              ? `Gemini Active (UI Key · ${geminiSettings.model})`
              : `Gemini Active (.env · ${health?.default_model ?? 'gemini-2.5-flash'})`
            : 'Local Fallback Mode (No Gemini Key)'}
        </span>
        <button type="button" className="btn" onClick={onOpenSettings}>
          <Settings size={15} />
          Settings
        </button>
      </div>
    </header>
  );
}
