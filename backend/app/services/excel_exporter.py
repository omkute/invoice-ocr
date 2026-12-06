"""Excel (.xlsx) workbook generator supporting multi-sheet and flat single-sheet exports."""

from io import BytesIO
import re
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from app.schemas import ExportRequest, FieldDefinition, FieldType


HEADER_FILL = PatternFill(start_color="1E3A5F", end_color="1E3A5F", fill_type="solid")
HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
LABEL_FILL = PatternFill(start_color="EEF2F7", end_color="EEF2F7", fill_type="solid")
LABEL_FONT = Font(name="Calibri", size=11, bold=True, color="1F2937")
BODY_FONT = Font(name="Calibri", size=11, color="111827")
THIN_BORDER = Border(
    left=Side(style="thin", color="D1D5DB"),
    right=Side(style="thin", color="D1D5DB"),
    top=Side(style="thin", color="D1D5DB"),
    bottom=Side(style="thin", color="D1D5DB"),
)


def _coerce_excel_value(value: Any, field_type: FieldType) -> Any:
    """Convert string numbers/currency into numeric types so Excel formulas work."""
    if value is None:
        return ""
    if isinstance(value, (int, float)):
        return value

    text = str(value).strip()
    if not text:
        return ""

    if field_type in ("number", "currency"):
        cleaned = re.sub(r"[,$€£¥₹\s]", "", text)
        # Handle accounting parentheses e.g. (123.45) -> -123.45
        if cleaned.startswith("(") and cleaned.endswith(")"):
            cleaned = "-" + cleaned[1:-1]
        try:
            num = float(cleaned)
            return int(num) if num.is_integer() and field_type == "number" else num
        except ValueError:
            return text

    return text


def _apply_number_format(cell: Any, value: Any, field_type: FieldType) -> None:
    """Apply clean Excel display formatting based on field type."""
    if isinstance(value, (int, float)):
        if field_type == "currency":
            cell.number_format = "#,##0.00"
        elif field_type == "number" and isinstance(value, float):
            cell.number_format = "#,##0.##"


def _autofit_columns(ws: Any, min_width: int = 12, max_width: int = 48) -> None:
    """Adjust column widths based on cell text lengths."""
    for col_idx, column_cells in enumerate(ws.columns, start=1):
        longest = 0
        for cell in column_cells:
            val_str = "" if cell.value is None else str(cell.value)
            longest = max(longest, len(val_str))
        ws.column_dimensions[get_column_letter(col_idx)].width = max(
            min_width, min(max_width, longest + 4)
        )


def _style_header_row(ws: Any, row_idx: int, col_count: int) -> None:
    """Apply uniform dark header styling across a table header row."""
    for col_idx in range(1, col_count + 1):
        cell = ws.cell(row=row_idx, column=col_idx)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="left", vertical="center")
        cell.border = THIN_BORDER
    ws.row_dimensions[row_idx].height = 24


def _write_summary_sheet(ws: Any, request: ExportRequest) -> None:
    """Populate the Summary worksheet with key-value document metadata."""
    ws.title = "Summary"
    ws.append(["Field", "Value"])
    _style_header_row(ws, row_idx=1, col_count=2)

    fields = request.template.header_fields
    if not fields and request.summary:
        fields = [
            FieldDefinition(key=k, label=k.replace("_", " ").title(), type="text")
            for k in request.summary.keys()
        ]

    for row_idx, field in enumerate(fields, start=2):
        raw_val = request.summary.get(field.key, "")
        coerced = _coerce_excel_value(raw_val, field.type)

        label_cell = ws.cell(row=row_idx, column=1, value=field.label)
        label_cell.fill = LABEL_FILL
        label_cell.font = LABEL_FONT
        label_cell.alignment = Alignment(horizontal="left", vertical="center")
        label_cell.border = THIN_BORDER

        val_cell = ws.cell(row=row_idx, column=2, value=coerced)
        val_cell.font = BODY_FONT
        val_cell.alignment = Alignment(
            horizontal="right" if isinstance(coerced, (int, float)) else "left",
            vertical="center",
        )
        val_cell.border = THIN_BORDER
        _apply_number_format(val_cell, coerced, field.type)

    ws.freeze_panes = "A2"
    _autofit_columns(ws)


def _resolve_line_item_columns(request: ExportRequest) -> list[FieldDefinition]:
    """Determine the column definitions for line items."""
    if request.template.line_item_columns:
        return request.template.line_item_columns
    if request.line_items:
        return [
            FieldDefinition(key=k, label=k.replace("_", " ").title(), type="text")
            for k in request.line_items[0].keys()
        ]
    return []


def _write_line_items_sheet(ws: Any, request: ExportRequest) -> None:
    """Populate the Line Items worksheet with tabular rows."""
    ws.title = "Line Items"
    columns = _resolve_line_item_columns(request)
    if not columns:
        ws.append(["Notice"])
        _style_header_row(ws, row_idx=1, col_count=1)
        ws.append(["No line-item rows were extracted for this document."])
        _autofit_columns(ws)
        return

    ws.append([col.label for col in columns])
    _style_header_row(ws, row_idx=1, col_count=len(columns))

    for row_idx, item in enumerate(request.line_items, start=2):
        for col_idx, col in enumerate(columns, start=1):
            coerced = _coerce_excel_value(item.get(col.key, ""), col.type)
            cell = ws.cell(row=row_idx, column=col_idx, value=coerced)
            cell.font = BODY_FONT
            cell.border = THIN_BORDER
            cell.alignment = Alignment(
                horizontal="right" if isinstance(coerced, (int, float)) else "left",
                vertical="center",
            )
            _apply_number_format(cell, coerced, col.type)

    ws.freeze_panes = "A2"
    _autofit_columns(ws)


def _write_flat_sheet(ws: Any, request: ExportRequest) -> None:
    """Populate a single flat worksheet combining header fields and line items."""
    ws.title = "Extracted Data"
    header_fields = request.template.header_fields or [
        FieldDefinition(key=k, label=k.replace("_", " ").title(), type="text")
        for k in request.summary.keys()
    ]
    line_cols = _resolve_line_item_columns(request)

    all_columns: list[tuple[str, FieldDefinition]] = [
        ("summary", field) for field in header_fields
    ] + [("line_item", col) for col in line_cols]

    if not all_columns:
        ws.append(["Notice"])
        _style_header_row(ws, row_idx=1, col_count=1)
        ws.append(["No structured fields available to export."])
        _autofit_columns(ws)
        return

    ws.append([col.label for _, col in all_columns])
    _style_header_row(ws, row_idx=1, col_count=len(all_columns))

    rows_source = request.line_items if request.line_items else [{}]
    for row_idx, item in enumerate(rows_source, start=2):
        for col_idx, (source_kind, col_def) in enumerate(all_columns, start=1):
            raw_val = (
                request.summary.get(col_def.key, "")
                if source_kind == "summary"
                else item.get(col_def.key, "")
            )
            coerced = _coerce_excel_value(raw_val, col_def.type)
            cell = ws.cell(row=row_idx, column=col_idx, value=coerced)
            cell.font = BODY_FONT
            cell.border = THIN_BORDER
            cell.alignment = Alignment(
                horizontal="right" if isinstance(coerced, (int, float)) else "left",
                vertical="center",
            )
            _apply_number_format(cell, coerced, col_def.type)

    ws.freeze_panes = "A2"
    _autofit_columns(ws)


def build_excel_workbook(request: ExportRequest) -> bytes:
    """Build an .xlsx workbook in memory and return raw bytes."""
    wb = Workbook()
    first_sheet = wb.active

    if request.export_mode == "flat":
        _write_flat_sheet(first_sheet, request)
    else:
        _write_summary_sheet(first_sheet, request)
        line_sheet = wb.create_sheet(title="Line Items")
        _write_line_items_sheet(line_sheet, request)

    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
