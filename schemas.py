from datetime import date
from decimal import Decimal
from enum import Enum
from pydantic import BaseModel, Field

class Currency(str, Enum):
    GBP = "GBP"
    USD = "USD"
    EUR = "EUR"
    AED = "AED"
    OTHER = "OTHER"

class Party(BaseModel):
    name :str | None = Field(description="Legal company name exactly as printed")
    address: str | None
    email: str | None
    tax_id: str | None = Field(description="VAT / TRN / EIN as printed, else null")

class LineItem(BaseModel):
    description: str | None
    part_number: str | None
    quantity: Decimal | None
    unit: str | None = Field(description="Unit of measure such as pcs, kg, m, only if written in the document. Words like 'each' or 'per item' describe the price, not a unit, so use null for those. Never assume a unit.")
    unit_price: Decimal | None
    line_total: Decimal | None
    material: str | None = Field(description="e.g. 6061-T6 aluminium, 316L stainless")
    tolerance: str | None = Field(description="Copy exactly as written in the document, character for character. Do not tidy or rewrite symbols.")

class UncertainField(BaseModel):
    field: str = Field(description="Name of the field the model is unsure about, e.g. total or required_delivery_date")
    reason: str = Field(description="One short sentence explaining why it is unsure")

class Invoice(BaseModel):
    invoice_number: str | None
    issue_date: date | None = Field(description="Date the document was issued, in YYYY-MM-DD format. Copy the year exactly written in the document. Null if not stated")
    due_date: date | None
    seller: Party | None
    buyer: Party | None
    currency: Currency | None
    line_items: list[LineItem]
    subtotal: Decimal | None = Field(description="Amount before tax, as a plain number only. Null if not stated. Never include words such as VAT or currency symbols.")
    tax_amount: Decimal | None = Field(description="Tax (VAT) amount as a plain number only. Null if no tax amount is stated. Never calculate it yourself.")
    total: Decimal | None = Field(description="Final amount payable including tax, as a plain number only. Null if not stated as a final figure. Never include words such as VAT")
    payment_terms: str | None
    uncertain_fields: list[UncertainField] = Field(description="Fields where the document is ambiguous or you had to guess between readings. Empty list if the document is clear. Do not list fields that are simply not stated.")

class RFQ(BaseModel):
    rfq_number: str | None
    buyer: Party | None
    issue_date: date | None = Field(description="Date the RFQ was issued, in YYYY-MM-DD format. Copy the year exactly as written in the document. Null if no date is written. Never use a placeholder date.")
    response_due_date: date | None = Field(description="Date by which suppliers must reply with their quote, in YYYY-MM-DD format. Copy the year exactly as written. Null if no specific date is written. Phrases like 'as soon as possible' are not dates. Never use a placeholder date.")
    required_delivery_date: date | None = Field(description="Date the buyer needs delivery, in YYYY-MM-DD format. Null if no specific date is written. Phrases like 'as soon as possible' are not dates. Never use a placeholder date.")
    currency: Currency | None
    line_items: list[LineItem]
    delivery_terms: str | None = Field(description="Incoterm code only, e.g. EXW, DAP, FOB. Put any place name in delivery_location, not here. Null if not stated.")
    delivery_location: str | None
    certifications_required: list[str]
    notes: str | None = Field(description="Text written in the document that does not fit any other field. Never add anything that is not stated.")
    uncertain_fields: list[UncertainField] = Field(description="Fields where the document is ambiguous or you had to guess between readings. Empty list if the document is clear. Do not list fields that are simply not stated.")