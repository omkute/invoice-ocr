"""FastAPI application entrypoint for PDF OCR extraction and Excel export."""

import json
from pathlib import Path
import re

from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from app.config import get_settings
from app.schemas import ExportRequest, ExtractResponse, TemplateDefinition
from app.services.docling_service import extract_with_docling
from app.services.excel_exporter import build_excel_workbook
from app.services.llm_structurer import structure_extracted_data
from app.templates_catalog import PRESET_TEMPLATES, get_preset_template

settings = get_settings()

app = FastAPI(
    title="PDF OCR to Structured Excel API",
    version="1.0.0",
    description="Hybrid Docling + Gemini PDF extraction and structured .xlsx export.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _resolve_template(
    template_id: str | None,
    template_json: str | None,
) -> TemplateDefinition:
    """Resolve the target schema from custom JSON or preset template ID."""
    if template_json and template_json.strip():
        try:
            return TemplateDefinition.model_validate(json.loads(template_json))
        except Exception as exc:
            raise HTTPException(
                status_code=422,
                detail=f"Invalid custom template JSON: {exc}",
            ) from exc

    chosen_id = (template_id or "invoice").strip()
    preset = get_preset_template(chosen_id)
    if preset is None:
        raise HTTPException(
            status_code=404,
            detail=f"Template '{chosen_id}' was not found.",
        )
    return preset


def _safe_xlsx_filename(source_filename: str) -> str:
    """Derive a clean .xlsx download filename from the uploaded PDF name."""
    stem = Path(source_filename or "extracted_data").stem
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", stem).strip("._") or "extracted_data"
    return f"{cleaned}.xlsx"


@app.get("/api/health")
def health_check() -> dict[str, object]:
    """Return service health and whether a server-side Gemini key is configured."""
    return {
        "status": "ok",
        "gemini_configured": bool(settings.gemini_api_key.strip()),
        "default_model": settings.gemini_model,
    }


@app.get("/api/templates", response_model=list[TemplateDefinition])
def list_templates() -> list[TemplateDefinition]:
    """Return all built-in preset document schema templates."""
    return PRESET_TEMPLATES


@app.post("/api/extract", response_model=ExtractResponse)
async def extract_pdf(
    file: UploadFile = File(...),
    template_id: str | None = Form(default=None),
    template_json: str | None = Form(default=None),
    start_page: int | None = Form(default=None),
    end_page: int | None = Form(default=None),
    x_gemini_api_key: str | None = Header(default=None),
    x_gemini_model: str | None = Header(default=None),
) -> ExtractResponse:
    """Extract text/tables from an uploaded PDF and map them into a structured schema."""
    filename = file.filename or "document.pdf"
    if not filename.lower().endswith(".pdf") and file.content_type not in (
        "application/pdf",
        "application/octet-stream",
        None,
    ):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    pdf_bytes = await file.read()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(pdf_bytes) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum allowed size of {settings.max_upload_mb} MB.",
        )
    if not pdf_bytes.lstrip().startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail="Uploaded file is not a valid PDF.")

    template = _resolve_template(template_id, template_json)

    try:
        docling_result = await run_in_threadpool(
            extract_with_docling,
            pdf_bytes,
            start_page,
            end_page,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Docling failed to process PDF: {exc}",
        ) from exc

    effective_key = (
        x_gemini_api_key.strip()
        if x_gemini_api_key and x_gemini_api_key.strip()
        else settings.gemini_api_key
    )
    effective_model = (
        x_gemini_model.strip()
        if x_gemini_model and x_gemini_model.strip()
        else settings.gemini_model
    )

    structured = await run_in_threadpool(
        structure_extracted_data,
        docling_result.raw_markdown,
        docling_result.raw_tables,
        template,
        effective_key,
        effective_model,
    )

    return ExtractResponse(
        filename=filename,
        page_count=docling_result.page_count,
        processed_pages=docling_result.processed_pages,
        extraction_mode=structured.extraction_mode,
        template_used=structured.template_used,
        summary=structured.summary,
        line_items=structured.line_items,
        raw_markdown=docling_result.raw_markdown,
        raw_tables=docling_result.raw_tables,
        warnings=structured.warnings,
    )


@app.post("/api/export")
def export_excel(payload: ExportRequest) -> Response:
    """Generate and stream an .xlsx workbook from reviewed structured data."""
    xlsx_bytes = build_excel_workbook(payload)
    download_name = _safe_xlsx_filename(payload.filename)
    return Response(
        content=xlsx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{download_name}"'},
    )
