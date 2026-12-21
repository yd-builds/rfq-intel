import logging
from llm import extract
from schemas import Invoice
from checks import review_invoice
from decimal import Decimal

logging.basicConfig(level=logging.INFO)

text = "Invoice INV-2001 from Apex Machining Ltd to Brightline Pumps, 5 Apr 2026. 10 x bracket, 304 stainless, £8.00 each. 4 x shaft, 316L stainless, £120.00 each. Total £560.00 + VAT."

r = extract(text, Invoice, system="Extract invoice data. Use null for anything not stated.")
print(r.parsed.model_dump_json(indent=2), r.cost_usd)

print(review_invoice("INV-2001", r.parsed))

r.parsed.subtotal = Decimal("600")
print(review_invoice("INV-2001", r.parsed))