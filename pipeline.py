from checks import review_invoice, review_rfq
from db import save_extraction
from llm import extract
from schemas import RFQ, Invoice
from prompts import system_prompt

SCHEMAS = {"rfq": (RFQ, review_rfq), "invoice": (Invoice, review_invoice)}

def process_document(name: str, doc_type: str, text: str) -> int:
    schema, review = SCHEMAS[doc_type]
    result = extract(text, schema, system=system_prompt(doc_type))
    flags = review(name, result.parsed)
    return save_extraction(name, doc_type, text, result, flags)