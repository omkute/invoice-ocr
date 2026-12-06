"""Unit tests for local fallback and Gemini response normalization."""

from app.schemas import RawTable
from app.services.llm_structurer import (
    _normalize_gemini_output,
    fallback_structure_data,
)
from app.templates_catalog import get_preset_template


def test_fallback_extracts_invoice_fields_and_table() -> None:
    invoice_template = get_preset_template("invoice")
    assert invoice_template is not None

    markdown = (
        "# Tax Invoice\n"
        "**Invoice Number**: INV-9942\n"
        "Invoice Date: 2026-11-15\n"
        "Vendor Name: Acme Cloud Corp\n"
        "Total Amount: $450.00\n"
    )
    tables = [
        RawTable(
            table_index=0,
            columns=["Description", "Qty", "Unit Price", "Amount"],
            rows=[
                ["API License", "1", "300.00", "300.00"],
                ["Onboarding", "3", "50.00", "150.00"],
            ],
        )
    ]

    result = fallback_structure_data(markdown, tables, invoice_template)
    assert result.extraction_mode == "local_fallback"
    assert result.summary["invoice_number"] == "INV-9942"
    assert result.summary["invoice_date"] == "2026-11-15"
    assert result.summary["vendor_name"] == "Acme Cloud Corp"
    assert result.summary["total_amount"] == "$450.00"
    assert len(result.line_items) == 2
    assert result.line_items[0]["description"] == "API License"
    assert result.line_items[0]["quantity"] == "1"
    assert result.line_items[1]["amount"] == "150.00"


def test_fallback_auto_infers_columns_for_general_table() -> None:
    general_template = get_preset_template("general_table")
    assert general_template is not None

    markdown = "# Quarterly Inventory\nDocument Date: 2026-10-01\n"
    tables = [
        RawTable(
            table_index=0,
            columns=["SKU", "Warehouse", "On Hand"],
            rows=[["A-10", "East", "42"]],
        )
    ]

    result = fallback_structure_data(markdown, tables, general_template)
    assert [c.label for c in result.template_used.line_item_columns] == [
        "SKU",
        "Warehouse",
        "On Hand",
    ]
    assert result.summary["document_title"] == "Quarterly Inventory"
    assert result.line_items == [{"sku": "A-10", "warehouse": "East", "on_hand": "42"}]


def test_normalize_gemini_output_handles_inferred_columns() -> None:
    general_template = get_preset_template("general_table")
    assert general_template is not None

    payload = {
        "summary": {"document_title": "Expense Report", "document_date": "2026-12-01"},
        "inferred_columns": [
            {"key": "category", "label": "Category", "type": "text"},
            {"key": "cost", "label": "Cost", "type": "currency"},
        ],
        "line_items": [{"category": "Travel", "cost": 120.5}],
    }
    resolved, summary, items = _normalize_gemini_output(payload, general_template)
    assert summary["document_title"] == "Expense Report"
    assert summary["notes"] == ""
    assert [c.key for c in resolved.line_item_columns] == ["category", "cost"]
    assert items == [{"category": "Travel", "cost": 120.5}]
