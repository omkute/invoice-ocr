import type {
  ExportRequest,
  ExtractResponse,
  GeminiSettings,
  HealthResponse,
  TemplateDefinition,
} from '../types';

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? '';

async function parseErrorDetail(res: Response): Promise<string> {
  try {
    const body = await res.json();
    if (typeof body?.detail === 'string') return body.detail;
  } catch {
    // ignore JSON parse failure
  }
  return `Request failed with status ${res.status}`;
}

export async function fetchHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_BASE}/api/health`);
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return (await res.json()) as HealthResponse;
}

export async function fetchPresetTemplates(): Promise<TemplateDefinition[]> {
  const res = await fetch(`${API_BASE}/api/templates`);
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return (await res.json()) as TemplateDefinition[];
}

export interface ExtractPdfParams {
  file: File;
  template: TemplateDefinition;
  startPage?: number;
  endPage?: number;
  geminiSettings: GeminiSettings;
}

export async function extractPdf({
  file,
  template,
  startPage,
  endPage,
  geminiSettings,
}: ExtractPdfParams): Promise<ExtractResponse> {
  const formData = new FormData();
  formData.append('file', file);

  if (template.is_preset) {
    formData.append('template_id', template.id);
  } else {
    formData.append('template_json', JSON.stringify(template));
  }

  if (startPage !== undefined) {
    formData.append('start_page', String(startPage));
  }
  if (endPage !== undefined) {
    formData.append('end_page', String(endPage));
  }

  const headers: Record<string, string> = {};
  if (geminiSettings.apiKey.trim()) {
    headers['X-Gemini-Api-Key'] = geminiSettings.apiKey.trim();
  }
  if (geminiSettings.model.trim()) {
    headers['X-Gemini-Model'] = geminiSettings.model.trim();
  }

  const res = await fetch(`${API_BASE}/api/extract`, {
    method: 'POST',
    headers,
    body: formData,
  });

  if (!res.ok) {
    throw new Error(await parseErrorDetail(res));
  }
  return (await res.json()) as ExtractResponse;
}

export async function downloadExcelExport(payload: ExportRequest): Promise<void> {
  const res = await fetch(`${API_BASE}/api/export`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });

  if (!res.ok) {
    throw new Error(await parseErrorDetail(res));
  }

  const blob = await res.blob();
  const disposition = res.headers.get('Content-Disposition') ?? '';
  const match = disposition.match(/filename="?([^"]+)"?/i);
  const fallbackName = `${payload.filename.replace(/\.pdf$/i, '') || 'extracted_data'}.xlsx`;
  const filename = match?.[1] ?? fallbackName;

  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}
