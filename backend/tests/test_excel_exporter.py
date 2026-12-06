"""Unit tests for the Excel workbook generator."""

from io import BytesIO
from openpyxl import load_workbook

from app.schemas import ExportRequest, FieldDefinition, TemplateDefinition
from app.services.excel_exporter import build_excel_workbook


def _sample_template() -> TemplateDefinition:
    return TemplateDefinition(
        id="invoice",
        name="Invoice",
        header_fields=[
            FieldDefinition(key="invoice_number", label="Invoice Number", type="text"),
            FieldDefinition(key="total_amount", label="Total Amount", type="currency"),
        ],
        line_item_columns=[
            FieldDefinition(key="description", label="Description", type="text"),
            FieldDefinition(key="quantity", label="Quantity", type="number"),
            FieldDefinition(key="amount", label="Amount", type="currency"),
        ],
    )


def test_build_multi_sheet_workbook() -> None:
    req = ExportRequest(
        filename="sample_invoice.pdf",
        export_mode="multi_sheet",
        template=_sample_template(),
        summary={"invoice_number": "INV-101", "total_amount": "$1,250.50"},
        line_items=[
            {"description": "OCR Setup", "quantity": "2", "amount": "500.00"},
            {"description": "Support", "quantity": "1", "amount": "750.50"},
        ],
    )
    xlsx_bytes = build_excel_workbook(req)
    wb = load_workbook(BytesIO(xlsx_bytes))

    assert wb.sheetnames == ["Summary", "Line Items"]
    summary_ws = wb["Summary"]
    assert summary_ws["A1"].value == "Field"
    assert summary_ws["B1"].value == "Value"
    assert summary_ws["A2"].value == "Invoice Number"
    assert summary_ws["B2"].value == "INV-101"
    assert summary_ws["A3"].value == "Total Amount"
    assert summary_ws["B3"].value == 1250.50

    items_ws = wb["Line Items"]
    assert [items_ws.cell(1, c).value for c in range(1, 4)] == [
        "Description",
        "Quantity",
        "Amount",
    ]
    assert items_ws["A2"].value == "OCR Setup"
    assert items_ws["B2"].value == 2
    assert items_ws["C2"].value == 500.0
    assert items_ws["C3"].value == 750.5


def test_build_flat_single_sheet_workbook() -> None:
    req = ExportRequest(
        filename="sample_invoice.pdf",
        export_mode="flat",
        template=_sample_template(),
        summary={"invoice_number": "INV-202", "total_amount": "300.00"},
        line_items=[
            {"description": "Widget A", "quantity": "3", "amount": "100.00"},
            {"description": "Widget B", "quantity": "2", "amount": "200.00"},
        ],
    )
    xlsx_bytes = build_excel_workbook(req)
    wb = load_workbook(BytesIO(xlsx_bytes))

    assert wb.sheetnames == ["Extracted Data"]
    ws = wb["Extracted Data"]
    assert [ws.cell(1, c).value for c in range(1, 6)] == [
        "Invoice Number",
        "Total Amount",
        "Description",
        "Quantity",
        "Amount",
    ]
    assert ws["A2"].value == "INV-202"
    assert ws["B2"].value == 300.0
    assert ws["C2"].value == "Widget A"
    assert ws["D2"].value == 3
    assert ws["A3"].value == "INV-202"
    assert ws["C3"].value == "Widget B"
