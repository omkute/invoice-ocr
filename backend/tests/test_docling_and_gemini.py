"""Tests for page-range validation, custom templates, and Gemini structuring path."""

import json
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.schemas import RawTable
from app.services.docling_service import DoclingExtractionResult, resolve_page_range
from app.services.llm_structurer import structure_extracted_data
from app.templates_catalog import get_preset_template

client = TestClient(app)


def test_resolve_page_range_valid_and_invalid() -> None:
    assert resolve_page_range(5, None, None) == (1, 5)
    assert resolve_page_range(5, 2, 10) == (2, 5)
    assert resolve_page_range(5, 2, 4) == (2, 4)

    with pytest.raises(ValueError, match="zero pages"):
        resolve_page_range(0, 1, 1)
    with pytest.raises(ValueError, match="1 or greater"):
        resolve_page_range(5, 0, 2)
    with pytest.raises(ValueError, match="exceeds total"):
        resolve_page_range(3, 4, 5)
    with pytest.raises(ValueError, match="cannot be greater than end page"):
        resolve_page_range(5, 4, 2)


def test_gemini_structuring_success_and_error_fallback() -> None:
    invoice_tpl = get_preset_template("invoice")
    assert invoice_tpl is not None

    mock_response = MagicMock()
    mock_response.text = json.dumps(
        {
            "summary": {
                "invoice_number": "INV-500",
                "vendor_name": "Starlight Labs",
                "total_amount": "840.00",
            },
            "line_items": [
                {
                    "description": "OCR API",
                    "quantity": 2,
                    "unit_price": 420.0,
                    "amount": 840.0,
                }
            ],
            "inferred_columns": [],
        }
    )
    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = mock_response

    with patch("app.services.llm_structurer.genai.Client", return_value=mock_client):
        res = structure_extracted_data(
            raw_markdown="# Invoice\nINV-500",
            raw_tables=[],
            template=invoice_tpl,
            api_key="fake-test-key",
            model_name="gemini-2.5-flash",
        )

    assert res.extraction_mode == "gemini"
    assert res.summary["invoice_number"] == "INV-500"
    assert res.summary["vendor_name"] == "Starlight Labs"
    assert res.line_items[0]["description"] == "OCR API"
    assert res.warnings == []

    # Now verify graceful fallback when Gemini raises an exception
    mock_client.models.generate_content.side_effect = RuntimeError("quota exceeded")
    with patch("app.services.llm_structurer.genai.Client", return_value=mock_client):
        fallback_res = structure_extracted_data(
            raw_markdown="Invoice Number: INV-500\n",
            raw_tables=[
                RawTable(
                    table_index=0,
                    columns=["Description", "Quantity", "Unit Price", "Amount"],
                    rows=[["OCR API", "2", "420.00", "840.00"]],
                )
            ],
            template=invoice_tpl,
            api_key="fake-test-key",
        )

    assert fallback_res.extraction_mode == "local_fallback"
    assert fallback_res.summary["invoice_number"] == "INV-500"
    assert any("Gemini extraction failed" in w for w in fallback_res.warnings)


def test_extract_with_custom_template_json_and_invalid_json() -> None:
    custom_tpl = {
        "id": "custom_po",
        "name": "Purchase Order",
        "description": "Custom PO",
        "is_preset": False,
        "header_fields": [{"key": "po_number", "label": "PO Number", "type": "text"}],
        "line_item_columns": [{"key": "sku", "label": "SKU", "type": "text"}],
    }
    fake_docling = DoclingExtractionResult(
        page_count=1,
        processed_pages=(1, 1),
        raw_markdown="PO Number: PO-42\n",
        raw_tables=[RawTable(table_index=0, columns=["SKU"], rows=[["ITEM-9"]])],
    )

    with patch("app.main.extract_with_docling", return_value=fake_docling):
        ok_res = client.post(
            "/api/extract",
            files={"file": ("po.pdf", b"%PDF-1.4\n%fake", "application/pdf")},
            data={"template_json": json.dumps(custom_tpl)},
        )
    assert ok_res.status_code == 200
    assert ok_res.json()["summary"]["po_number"] == "PO-42"
    assert ok_res.json()["line_items"] == [{"sku": "ITEM-9"}]

    bad_res = client.post(
        "/api/extract",
        files={"file": ("po.pdf", b"%PDF-1.4\n%fake", "application/pdf")},
        data={"template_json": "{not valid json"},
    )
    assert bad_res.status_code == 422
