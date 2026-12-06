"""Docling-based PDF OCR, layout analysis, and table extraction."""

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import tempfile

import pypdfium2 as pdfium
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.document_converter import DocumentConverter, PdfFormatOption

from app.schemas import RawTable


@dataclass
class DoclingExtractionResult:
    """Intermediate output produced by Docling for a PDF page range."""

    page_count: int
    processed_pages: tuple[int, int]
    raw_markdown: str
    raw_tables: list[RawTable]


@lru_cache(maxsize=1)
def _get_converter() -> DocumentConverter:
    """Create and cache a Docling DocumentConverter with OCR and table extraction enabled."""
    pipeline_options = PdfPipelineOptions()
    pipeline_options.do_ocr = True
    pipeline_options.do_table_structure = True
    return DocumentConverter(
        format_options={
            InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options),
        }
    )


def get_pdf_page_count(pdf_path: Path) -> int:
    """Return the number of pages in a PDF file using pypdfium2."""
    pdf_doc = pdfium.PdfDocument(str(pdf_path))
    try:
        return len(pdf_doc)
    finally:
        pdf_doc.close()


def resolve_page_range(
    total_pages: int,
    start_page: int | None,
    end_page: int | None,
) -> tuple[int, int]:
    """Validate and normalize a 1-indexed inclusive PDF page range."""
    if total_pages < 1:
        raise ValueError("The uploaded PDF contains zero pages.")

    resolved_start = 1 if start_page is None else start_page
    resolved_end = total_pages if end_page is None else end_page

    if resolved_start < 1 or resolved_end < 1:
        raise ValueError("Page numbers must be 1 or greater.")
    if resolved_start > total_pages:
        raise ValueError(
            f"Start page {resolved_start} exceeds total page count ({total_pages})."
        )
    if resolved_start > resolved_end:
        raise ValueError(
            f"Start page ({resolved_start}) cannot be greater than end page ({resolved_end})."
        )

    resolved_end = min(resolved_end, total_pages)
    return (resolved_start, resolved_end)


def _table_dataframe_to_raw(df: object, table_index: int) -> RawTable:
    """Convert a pandas DataFrame returned by Docling into a clean RawTable."""
    columns = [str(col).strip() or f"Column {i + 1}" for i, col in enumerate(df.columns)]  # type: ignore[attr-defined]
    rows: list[list[str]] = []
    for record in df.itertuples(index=False, name=None):  # type: ignore[attr-defined]
        rows.append(["" if val is None else str(val).strip() for val in record])
    return RawTable(table_index=table_index, columns=columns, rows=rows)


def extract_with_docling(
    pdf_bytes: bytes,
    start_page: int | None = None,
    end_page: int | None = None,
) -> DoclingExtractionResult:
    """Run Docling layout/OCR/table extraction on raw PDF bytes."""
    if not pdf_bytes:
        raise ValueError("Uploaded PDF file is empty.")

    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=True) as tmp_file:
        tmp_file.write(pdf_bytes)
        tmp_file.flush()
        tmp_path = Path(tmp_file.name)

        total_pages = get_pdf_page_count(tmp_path)
        page_range = resolve_page_range(total_pages, start_page, end_page)

        converter = _get_converter()
        conversion = converter.convert(tmp_path, page_range=page_range)
        doc = conversion.document

        raw_markdown = doc.export_to_markdown()
        raw_tables: list[RawTable] = []
        for idx, table in enumerate(getattr(doc, "tables", [])):
            try:
                df = table.export_to_dataframe(doc=doc)
                raw_tables.append(_table_dataframe_to_raw(df, idx))
            except Exception:
                # Skip malformed table objects without failing the entire document
                continue

        return DoclingExtractionResult(
            page_count=total_pages,
            processed_pages=page_range,
            raw_markdown=raw_markdown,
            raw_tables=raw_tables,
        )
