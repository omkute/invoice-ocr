import type { GeminiSettings, TemplateDefinition } from '../types';

const CUSTOM_TEMPLATES_KEY = 'ocr_custom_templates_v1';
const GEMINI_SETTINGS_KEY = 'ocr_gemini_settings_v1';

export function loadCustomTemplates(): TemplateDefinition[] {
  try {
    const raw = localStorage.getItem(CUSTOM_TEMPLATES_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export function saveCustomTemplates(templates: TemplateDefinition[]): void {
  localStorage.setItem(CUSTOM_TEMPLATES_KEY, JSON.stringify(templates));
}

export function loadGeminiSettings(): GeminiSettings {
  try {
    const raw = localStorage.getItem(GEMINI_SETTINGS_KEY);
    if (!raw) return { apiKey: '', model: 'gemini-2.5-flash' };
    const parsed = JSON.parse(raw) as Partial<GeminiSettings>;
    return {
      apiKey: typeof parsed.apiKey === 'string' ? parsed.apiKey : '',
      model: typeof parsed.model === 'string' && parsed.model ? parsed.model : 'gemini-2.5-flash',
    };
  } catch {
    return { apiKey: '', model: 'gemini-2.5-flash' };
  }
}

export function saveGeminiSettings(settings: GeminiSettings): void {
  localStorage.setItem(GEMINI_SETTINGS_KEY, JSON.stringify(settings));
}
