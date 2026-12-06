"""Built-in preset schema templates for common document types."""

from app.schemas import FieldDefinition, TemplateDefinition

PRESET_TEMPLATES: list[TemplateDefinition] = [
    TemplateDefinition(
        id="invoice",
        name="Invoice",
        description="Vendor invoices with billing metadata and itemized line items.",
        is_preset=True,
        header_fields=[
            FieldDefinition(key="invoice_number", label="Invoice Number", type="text"),
            FieldDefinition(key="invoice_date", label="Invoice Date", type="date"),
            FieldDefinition(key="due_date", label="Due Date", type="date"),
            FieldDefinition(key="vendor_name", label="Vendor Name", type="text"),
            FieldDefinition(key="customer_name", label="Customer Name", type="text"),
            FieldDefinition(key="currency", label="Currency", type="text"),
            FieldDefinition(key="subtotal", label="Subtotal", type="currency"),
            FieldDefinition(key="tax", label="Tax", type="currency"),
            FieldDefinition(key="total_amount", label="Total Amount", type="currency"),
        ],
        line_item_columns=[
            FieldDefinition(key="description", label="Description", type="text"),
            FieldDefinition(key="quantity", label="Quantity", type="number"),
            FieldDefinition(key="unit_price", label="Unit Price", type="currency"),
            FieldDefinition(key="amount", label="Amount", type="currency"),
        ],
    ),
    TemplateDefinition(
        id="receipt",
        name="Receipt",
        description="Retail or expense receipts with merchant totals and purchased items.",
        is_preset=True,
        header_fields=[
            FieldDefinition(key="merchant_name", label="Merchant Name", type="text"),
            FieldDefinition(key="receipt_date", label="Receipt Date", type="date"),
            FieldDefinition(key="receipt_number", label="Receipt Number", type="text"),
            FieldDefinition(key="payment_method", label="Payment Method", type="text"),
            FieldDefinition(key="subtotal", label="Subtotal", type="currency"),
            FieldDefinition(key="tax", label="Tax", type="currency"),
            FieldDefinition(key="total_amount", label="Total Amount", type="currency"),
        ],
        line_item_columns=[
            FieldDefinition(key="item", label="Item", type="text"),
            FieldDefinition(key="quantity", label="Quantity", type="number"),
            FieldDefinition(key="price", label="Price", type="currency"),
        ],
    ),
    TemplateDefinition(
        id="bank_statement",
        name="Bank Statement",
        description="Account summaries and transaction ledger tables.",
        is_preset=True,
        header_fields=[
            FieldDefinition(key="account_holder", label="Account Holder", type="text"),
            FieldDefinition(key="account_number", label="Account Number", type="text"),
            FieldDefinition(key="statement_period", label="Statement Period", type="text"),
            FieldDefinition(key="opening_balance", label="Opening Balance", type="currency"),
            FieldDefinition(key="closing_balance", label="Closing Balance", type="currency"),
        ],
        line_item_columns=[
            FieldDefinition(key="date", label="Date", type="date"),
            FieldDefinition(key="description", label="Description", type="text"),
            FieldDefinition(key="debit", label="Debit", type="currency"),
            FieldDefinition(key="credit", label="Credit", type="currency"),
            FieldDefinition(key="balance", label="Balance", type="currency"),
        ],
    ),
    TemplateDefinition(
        id="general_table",
        name="General Document / Auto-Table",
        description="Auto-detects tables and key document metadata when layout varies.",
        is_preset=True,
        header_fields=[
            FieldDefinition(key="document_title", label="Document Title", type="text"),
            FieldDefinition(key="document_date", label="Document Date", type="date"),
            FieldDefinition(key="reference_id", label="Reference ID", type="text"),
            FieldDefinition(key="notes", label="Notes", type="text"),
        ],
        line_item_columns=[],
    ),
]


def get_preset_template(template_id: str) -> TemplateDefinition | None:
    """Look up a preset template by its ID."""
    for template in PRESET_TEMPLATES:
        if template.id == template_id:
            return template
    return None
