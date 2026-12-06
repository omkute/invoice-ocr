"""FastAPI endpoint tests using TestClient."""

from io import BytesIO
from unittest.mock import patch

from fastapi.testclient import TestClient
from openpyxl import load_workbook

from app.main import app
from app.schemas import RawTable
from app.services.docling_service import DoclingExtractionResult

client = TestClient(app)


def test_health_and_templates_endpoints() -> None:
    health_res = client.get("/api/health")
    assert health_res.status_code == 200
    assert health_res.json()["status"] == "ok"

    tpl_res = client.get("/api/templates")
    assert tpl_res.status_code == 200
    templates = tpl_res.json()
    ids = {t["id"] for t in templates}
    assert {"invoice", "receipt", "bank_statement", "general_table"}.issubset(ids)


def test_extract_rejects_non_pdf_bytes() -> None:
    res = client.post(
        "/api/extract",
        files={"file": ("notes.txt", b"hello world", "text/plain")},
    )
    assert res.status_code == 400


def test_extract_and_export_roundtrip() -> None:
    fake_docling = DoclingExtractionResult(
        page_count=2,
        processed_pages=(1, 2),
        raw_markdown="# Invoice\nInvoice Number: INV-77\nTotal Amount: 99.00\n",
        raw_tables=[
            RawTable(
                table_index=0,
                columns=["Description", "Quantity", "Unit Price", "Amount"],
                rows=[["Consulting", "1", "99.00", "99.00"]],
            )
        ],
    )

    with patch("app.main.extract_with_docling", return_value=fake_docling):
        res = client.post(
            "/api/extract",
            files={"file": ("inv77.pdf", b"%PDF-1.4\n%fake", "application/pdf")},
            data={"template_id": "invoice", "start_page": "1", "end_page": "2"},
        )

    assert res.status_code == 200
    body = res.json()
    assert body["page_count"] == 2
    assert body["processed_pages"] == [1, 2]
    assert body["extraction_mode"] == "local_fallback"
    assert body["summary"]["invoice_number"] == "INV-77"
    assert body["line_items"][0]["description"] == "Consulting"

    export_res = client.post(
        "/api/export",
        json={
            "filename": body["filename"],
            "export_mode": "multi_sheet",
            "template": body["template_used"],
            "summary": body["summary"],
            "line_items": body["line_items"],
        },
    )
    assert export_res.status_code == 200
    assert (
        export_res.headers["content-type"]
        == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    wb = load_workbook(BytesIO(export_res.content))
    assert wb.sheetnames == ["Summary", "Line Items"]
    assert wb["Line Items"]["A2"].value == "Consulting"
