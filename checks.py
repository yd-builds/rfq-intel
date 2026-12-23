from datetime import date
from decimal import Decimal

def has_junk(text: str) -> bool:
    return any(ord(c) < 32 for c in text)

def has_junk_allow(text: str, allowed: str) -> bool:
    return any(ord(c) < 32 and c not in allowed for c in text)

def check_tolerance(document: str, value: str) -> dict| None:
    if has_junk(value):
        return {
            'document': document,
            'field': 'tolerance',
            'value': value,
            'message': 'Contains invisible junk characters. Please check the original document.',
        }
    return None

def check_issue_date(document: str, value: date | None) -> dict | None:
    if value is None:
        return None
    if value.year < 2000 or value.year > 2100:
        return {
            'document': document,
            'field': 'issue_date',
            'value': str(value),
            'message': 'The year looks wrong. Please check the original document.',
        }
    return None

def check_subtotal(document: str, line_totals: list[Decimal | None], subtotal: Decimal | None) -> dict | None:
    if subtotal is None:
        return None
    if any(t is None for t in line_totals):
        return None
    if sum(line_totals) != subtotal:
        return {
            'document': document,
            'field': 'subtotal',
            'value': str(subtotal),
            'message': f'Line items add up to {sum(line_totals)}, but the subtotal says {subtotal}. Please check the original document.',
        }
    return None

def review_invoice(document: str, invoice) -> list[dict]:
    flags = []
    candidates = [
        check_issue_date(document, invoice.issue_date),
        check_subtotal(document, [item.line_total for item in invoice.line_items], invoice.subtotal),
        check_computed_subtotal(document, invoice.line_items, invoice.subtotal),
    ]
    for flag in candidates:
        if flag is not None:
            flags.append(flag)
    return flags

def check_computed_subtotal(document: str, line_items: list, subtotal: Decimal | None) -> dict | None:
    if subtotal is None:
        return None
    if any(item.quantity is None or item.unit_price is None for item in line_items):
        return None
    computed = sum(item.quantity * item.unit_price for item in line_items)
    if computed != subtotal:
        return {
            'document': document,
            'field': 'subtotal',
            'value': str(subtotal),
            'message': f'Quantity times unit price adds up to {computed}, but the subtotal says {subtotal}. Please check the original document.',
        }
    return None

def review_rfq(document: str, rfq) -> list[dict]:
    flags = []
    candidates = [
        check_date_plausible(document, 'issue_date', rfq.issue_date),
        check_date_plausible(document, 'response_due_date', rfq.response_due_date),
        check_date_plausible(document, 'required_delivery_date', rfq.required_delivery_date),
    ]
    for item in rfq.line_items:
        if item.tolerance is not None:
            candidates.append(check_tolerance(document, item.tolerance))
    for flag in candidates:
        if flag is not None:
            flags.append(flag)
    return flags

def check_date_plausible(document: str, field: str, value: date | None) -> dict | None:
    if value is None:
        return None
    if value.year < 2000 or value.year > 2100:
        return {
            'document': document,
            'field': field,
            'value': str(value),
            'message': 'The year looks wrong. Please check the original document.',
        }
    return None

def flags_from_uncertain(document: str, uncertain_fields: list) -> list[dict]:
    return [
        {
            'document': document,
            'field': item.field,
            'value': None,
            'message': f'The model was unsure: {item.reason} Please check the original document.',
        }
        for item in uncertain_fields
    ]
