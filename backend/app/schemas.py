"""Pydantic schemas shared across extraction, templates, and Excel export."""

from typing import Any, Literal
from pydantic import BaseModel, Field


FieldType = Literal["text", "number", "currency", "date"]
ExportMode = Literal["multi_sheet", "flat"]
ExtractionMode = Literal["gemini", "local_fallback"]


class FieldDefinition(BaseModel):
    """Definition of a single header field or line-item column."""

    key: str = Field(..., min_length=1, description="Machine-readable field identifier")
    label: str = Field(..., min_length=1, description="Human-readable Excel column/field label")
    type: FieldType = "text"


class TemplateDefinition(BaseModel):
    """Schema template specifying header fields and repeating line-item columns."""

    id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    description: str = ""
    is_preset: bool = False
    header_fields: list[FieldDefinition] = Field(default_factory=list)
    line_item_columns: list[FieldDefinition] = Field(default_factory=list)


class RawTable(BaseModel):
    """A raw table extracted directly by Docling."""

    table_index: int
    columns: list[str]
    rows: list[list[str]]


class ExtractResponse(BaseModel):
    """Structured extraction payload returned to the review UI."""

    filename: str
    page_count: int
    processed_pages: tuple[int, int]
    extraction_mode: ExtractionMode
    template_used: TemplateDefinition
    summary: dict[str, Any]
    line_items: list[dict[str, Any]]
    raw_markdown: str
    raw_tables: list[RawTable] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class ExportRequest(BaseModel):
    """Payload submitted from the review UI to generate an .xlsx workbook."""

    filename: str = "extracted_data.pdf"
    export_mode: ExportMode = "multi_sheet"
    template: TemplateDefinition
    summary: dict[str, Any] = Field(default_factory=dict)
    line_items: list[dict[str, Any]] = Field(default_factory=list)
