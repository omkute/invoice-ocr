export type FieldType = 'text' | 'number' | 'currency' | 'date';
export type ExportMode = 'multi_sheet' | 'flat';
export type ExtractionMode = 'gemini' | 'local_fallback';

export interface FieldDefinition {
  key: string;
  label: string;
  type: FieldType;
}

export interface TemplateDefinition {
  id: string;
  name: string;
  description: string;
  is_preset: boolean;
  header_fields: FieldDefinition[];
  line_item_columns: FieldDefinition[];
}

export interface RawTable {
  table_index: number;
  columns: string[];
  rows: string[][];
}

export interface ExtractResponse {
  filename: string;
  page_count: number;
  processed_pages: [number, number];
  extraction_mode: ExtractionMode;
  template_used: TemplateDefinition;
  summary: Record<string, string | number>;
  line_items: Array<Record<string, string | number>>;
  raw_markdown: string;
  raw_tables: RawTable[];
  warnings: string[];
}

export interface ExportRequest {
  filename: string;
  export_mode: ExportMode;
  template: TemplateDefinition;
  summary: Record<string, string | number>;
  line_items: Array<Record<string, string | number>>;
}

export interface HealthResponse {
  status: string;
  gemini_configured: boolean;
  default_model: string;
}

export interface GeminiSettings {
  apiKey: string;
  model: string;
}
