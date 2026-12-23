BASE = (
    "Extract {doc_type} data. Use null for anything not stated. "
    "If a field is ambiguous and you had to choose between readings, still give your best reading "
    "and list the field in uncertain_fields with a short reason."
)

INVOICE_RULES = """

Line items are products or materials only. Never create a line item for a discount, a delivery or carriage charge, tax, or a total. Those lines are not products.

Example:
Text: "Invoice 2210 dated 3 March 2026. 8 x coupling, 316L, £20.00 each, £160.00. Less 5% account discount -£8.00. Delivery £15.00. Subtotal £167.00."
Correct line_items: exactly one item, with description "coupling", quantity 8, unit_price 20, line_total 160 and material "316L". The discount and the delivery charge are not line items."""


def system_prompt(doc_type: str) -> str:
    prompt = BASE.format(doc_type=doc_type)
    if doc_type == "invoice":
        prompt += INVOICE_RULES
    return prompt