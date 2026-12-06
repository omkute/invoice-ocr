"""Hybrid structured extraction using Google Gemini with local rule-based fallback."""

from dataclasses import dataclass
import json
import re
from typing import Any

from google import genai
from google.genai import types

from app.schemas import ExtractionMode, FieldDefinition, RawTable, TemplateDefinition


@dataclass
class StructuredExtractionResult:
    """Structured summary and line items mapped to a template."""

    extraction_mode: ExtractionMode
    template_used: TemplateDefinition
    summary: dict[str, Any]
    line_items: list[dict[str, Any]]
    warnings: list[str]


def _normalize_token(text: str) -> str:
    """Normalize a field name or header to lowercase alphanumeric characters."""
    return re.sub(r"[^a-z0-9]+", "", text.lower())


def _slugify_key(label: str, existing_keys: set[str], index: int) -> str:
    """Convert an arbitrary column header into a unique snake_case key."""
    base = re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_") or f"col_{index + 1}"
    candidate = base
    suffix = 2
    while candidate in existing_keys:
        candidate = f"{base}_{suffix}"
        suffix += 1
    existing_keys.add(candidate)
    return candidate


def _extract_kv_candidates(markdown: str, raw_tables: list[RawTable]) -> list[tuple[str, str]]:
    """Collect candidate (key, value) pairs from Markdown lines and 2-column tables."""
    candidates: list[tuple[str, str]] = []

    for line in markdown.splitlines():
        stripped = line.strip().lstrip("-*•").strip()
        if not stripped or stripped.startswith("|") or stripped.startswith("#"):
            continue
        # Handle **Key**: Value or Key: Value
        cleaned = stripped.replace("**", "").replace("__", "")
        if ":" in cleaned:
            key_part, val_part = cleaned.split(":", 1)
            key_clean = key_part.strip()
            val_clean = val_part.strip()
            if 1 <= len(key_clean) <= 60 and val_clean:
                candidates.append((key_clean, val_clean))

    # Also treat 2-column tables as key-value blocks when helpful
    for table in raw_tables:
        if len(table.columns) == 2:
            if table.columns[0].strip() and table.columns[1].strip():
                candidates.append((table.columns[0].strip(), table.columns[1].strip()))
            for row in table.rows:
                if len(row) == 2 and row[0].strip() and row[1].strip():
                    candidates.append((row[0].strip(), row[1].strip()))

    return candidates


def _match_field_value(
    field: FieldDefinition,
    candidates: list[tuple[str, str]],
) -> str:
    """Find the best candidate value matching a header field."""
    target_key = _normalize_token(field.key)
    target_label = _normalize_token(field.label)

    # Exact normalized match first
    for cand_key, cand_val in candidates:
        norm_cand = _normalize_token(cand_key)
        if norm_cand in (target_key, target_label):
            return cand_val

    # Substring match second
    for cand_key, cand_val in candidates:
        norm_cand = _normalize_token(cand_key)
        if not norm_cand:
            continue
        if (
            target_label in norm_cand
            or norm_cand in target_label
            or target_key in norm_cand
        ):
            return cand_val

    return ""


def _pick_best_table(
    raw_tables: list[RawTable],
    columns: list[FieldDefinition],
) -> RawTable | None:
    """Choose the Docling table most relevant to the template line-item columns."""
    if not raw_tables:
        return None
    if not columns:
        return max(raw_tables, key=lambda t: len(t.rows) * max(1, len(t.columns)))

    target_tokens = {_normalize_token(c.key) for c in columns} | {
        _normalize_token(c.label) for c in columns
    }

    def score_table(table: RawTable) -> tuple[int, int]:
        col_tokens = [_normalize_token(col) for col in table.columns]
        overlap = sum(
            1
            for tok in col_tokens
            if tok and any(tok in t or t in tok for t in target_tokens if t)
        )
        return (overlap, len(table.rows))

    return max(raw_tables, key=score_table)


def fallback_structure_data(
    raw_markdown: str,
    raw_tables: list[RawTable],
    template: TemplateDefinition,
    warning: str | None = None,
) -> StructuredExtractionResult:
    """Map Docling Markdown and tables into the template deterministically without an LLM."""
    warnings: list[str] = []
    if warning:
        warnings.append(warning)
    else:
        warnings.append(
            "No Gemini API key configured; used local rule-based & Docling table extraction."
        )

    candidates = _extract_kv_candidates(raw_markdown, raw_tables)
    summary: dict[str, Any] = {
        field.key: _match_field_value(field, candidates)
        for field in template.header_fields
    }

    # Fallback title for general_table if empty
    if "document_title" in summary and not summary["document_title"]:
        for line in raw_markdown.splitlines():
            stripped = line.strip()
            if stripped.startswith("#"):
                summary["document_title"] = stripped.lstrip("#").strip()
                break

    resolved_template = template.model_copy(deep=True)
    best_table = _pick_best_table(raw_tables, template.line_item_columns)
    line_items: list[dict[str, Any]] = []

    if best_table is not None:
        if not resolved_template.line_item_columns:
            used_keys: set[str] = set()
            resolved_template.line_item_columns = [
                FieldDefinition(
                    key=_slugify_key(col, used_keys, idx),
                    label=col,
                    type="text",
                )
                for idx, col in enumerate(best_table.columns)
            ]
            for row in best_table.rows:
                item = {
                    col_def.key: (row[idx] if idx < len(row) else "")
                    for idx, col_def in enumerate(resolved_template.line_item_columns)
                }
                line_items.append(item)
        else:
            # Map raw table columns to template line-item columns
            col_mapping: dict[int, str] = {}
            assigned_keys: set[str] = set()
            for idx, raw_col in enumerate(best_table.columns):
                norm_raw = _normalize_token(raw_col)
                for col_def in resolved_template.line_item_columns:
                    if col_def.key in assigned_keys:
                        continue
                    norm_key = _normalize_token(col_def.key)
                    norm_lbl = _normalize_token(col_def.label)
                    if norm_raw and (
                        norm_raw in (norm_key, norm_lbl)
                        or norm_key in norm_raw
                        or norm_lbl in norm_raw
                    ):
                        col_mapping[idx] = col_def.key
                        assigned_keys.add(col_def.key)
                        break

            # Positional fallback for any unmapped columns
            remaining_defs = [
                c.key for c in resolved_template.line_item_columns if c.key not in assigned_keys
            ]
            for idx in range(len(best_table.columns)):
                if idx not in col_mapping and remaining_defs:
                    col_mapping[idx] = remaining_defs.pop(0)

            for row in best_table.rows:
                item = {col_def.key: "" for col_def in resolved_template.line_item_columns}
                for idx, val in enumerate(row):
                    target_key = col_mapping.get(idx)
                    if target_key:
                        item[target_key] = val
                line_items.append(item)

    return StructuredExtractionResult(
        extraction_mode="local_fallback",
        template_used=resolved_template,
        summary=summary,
        line_items=line_items,
        warnings=warnings,
    )


def _build_gemini_prompt(
    raw_markdown: str,
    raw_tables: list[RawTable],
    template: TemplateDefinition,
) -> str:
    """Build a structured extraction prompt for Gemini."""
    header_spec = [
        {"key": f.key, "label": f.label, "type": f.type}
        for f in template.header_fields
    ]
    line_item_spec = [
        {"key": f.key, "label": f.label, "type": f.type}
        for f in template.line_item_columns
    ]
    tables_payload = [
        {"table_index": t.table_index, "columns": t.columns, "rows": t.rows}
        for t in raw_tables
    ]

    if line_item_spec:
        line_item_instruction = (
            f"Extract repeating line items / table rows matching these exact column keys: "
            f"{json.dumps(line_item_spec)}. "
            f"Return `inferred_columns` as an empty list []."
        )
    else:
        line_item_instruction = (
            "This template has no pre-defined line-item columns. Detect the primary tabular data "
            "in the document, define clean column schemas in `inferred_columns` (objects with "
            "`key`, `label`, `type` in ['text','number','currency','date']), and populate `line_items` "
            "as a list of row objects matching those keys."
        )

    return (
        "You are a precision document data extraction engine. "
        "Convert the OCR/Docling-parsed document content below into clean, structured JSON.\n\n"
        f"Target Template: {template.name}\n"
        f"Header Fields (populate all keys in `summary`; use empty string \"\" if missing): "
        f"{json.dumps(header_spec)}\n"
        f"{line_item_instruction}\n\n"
        "Rules:\n"
        "- Preserve numeric values cleanly (omit currency symbols inside number/currency fields when unambiguous, "
        "or keep standard decimal format like '1250.00').\n"
        "- Do not invent data that is not in the document.\n"
        "- Return ONLY valid JSON with top-level keys: `summary` (object), `line_items` (array of objects), "
        "and `inferred_columns` (array of objects).\n\n"
        "--- DOCLING MARKDOWN ---\n"
        f"{raw_markdown[:40000]}\n\n"
        "--- DOCLING EXTRACTED TABLES (JSON) ---\n"
        f"{json.dumps(tables_payload)[:20000]}\n"
    )


def _normalize_gemini_output(
    payload: dict[str, Any],
    template: TemplateDefinition,
) -> tuple[TemplateDefinition, dict[str, Any], list[dict[str, Any]]]:
    """Ensure Gemini JSON output conforms strictly to template field keys."""
    resolved_template = template.model_copy(deep=True)
    raw_summary = payload.get("summary")
    summary_dict = raw_summary if isinstance(raw_summary, dict) else {}

    normalized_summary = {
        field.key: ("" if summary_dict.get(field.key) is None else summary_dict.get(field.key))
        for field in resolved_template.header_fields
    }

    raw_items = payload.get("line_items")
    items_list = raw_items if isinstance(raw_items, list) else []

    if not resolved_template.line_item_columns:
        inferred = payload.get("inferred_columns")
        used_keys: set[str] = set()
        if isinstance(inferred, list) and inferred:
            cols: list[FieldDefinition] = []
            for idx, col in enumerate(inferred):
                if not isinstance(col, dict):
                    continue
                label = str(col.get("label") or col.get("key") or f"Column {idx + 1}").strip()
                raw_key = str(col.get("key") or label)
                key = _slugify_key(raw_key, used_keys, idx)
                col_type = col.get("type")
                if col_type not in ("text", "number", "currency", "date"):
                    col_type = "text"
                cols.append(FieldDefinition(key=key, label=label, type=col_type))
            resolved_template.line_item_columns = cols
        elif items_list and isinstance(items_list[0], dict):
            resolved_template.line_item_columns = [
                FieldDefinition(
                    key=_slugify_key(str(k), used_keys, idx),
                    label=str(k).replace("_", " ").title(),
                    type="text",
                )
                for idx, k in enumerate(items_list[0].keys())
            ]

    normalized_items: list[dict[str, Any]] = []
    for row in items_list:
        if not isinstance(row, dict):
            continue
        normalized_items.append(
            {
                col.key: ("" if row.get(col.key) is None else row.get(col.key))
                for col in resolved_template.line_item_columns
            }
        )

    return resolved_template, normalized_summary, normalized_items


def structure_extracted_data(
    raw_markdown: str,
    raw_tables: list[RawTable],
    template: TemplateDefinition,
    api_key: str = "",
    model_name: str = "gemini-2.5-flash",
) -> StructuredExtractionResult:
    """Structure extracted PDF text/tables with Gemini, falling back locally if unavailable."""
    cleaned_key = api_key.strip()
    if not cleaned_key:
        return fallback_structure_data(raw_markdown, raw_tables, template)

    prompt = _build_gemini_prompt(raw_markdown, raw_tables, template)
    try:
        client = genai.Client(api_key=cleaned_key)
        response = client.models.generate_content(
            model=model_name.strip() or "gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.0,
                response_mime_type="application/json",
            ),
        )
        raw_text = (response.text or "").strip()
        parsed = json.loads(raw_text)
        if not isinstance(parsed, dict):
            raise ValueError("Gemini response JSON root is not an object.")

        resolved_template, summary, line_items = _normalize_gemini_output(parsed, template)
        return StructuredExtractionResult(
            extraction_mode="gemini",
            template_used=resolved_template,
            summary=summary,
            line_items=line_items,
            warnings=[],
        )
    except Exception as exc:
        return fallback_structure_data(
            raw_markdown,
            raw_tables,
            template,
            warning=f"Gemini extraction failed ({exc}); fell back to local rule-based parsing.",
        )
