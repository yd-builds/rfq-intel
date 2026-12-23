from decimal import Decimal, InvalidOperation
from golden_set import CASES
from llm import extract
from schemas import RFQ, Invoice
from prompts import system_prompt

SCHEMAS = {"rfq": RFQ, "invoice": Invoice}


def same(got, want):
    if got is None or want is None:
        return got is None and want is None
    try:
        return Decimal(str(got)) == Decimal(str(want))
    except InvalidOperation:
        return str(got) == str(want)


def compare(data, expected):
    results = []
    for field, want in expected.items():
        if field == "line_items":
            got_items = data["line_items"]
            results.append(("line item count", len(want), len(got_items), len(want) == len(got_items)))
            for i, want_item in enumerate(want):
                if i >= len(got_items):
                    break
                for key, want_value in want_item.items():
                    got_value = got_items[i][key]
                    results.append((f"line_items[{i}].{key}", want_value, got_value, same(got_value, want_value)))
        else:
            got = data[field]
            results.append((field, want, got, same(got, want)))
    return results


checks_total = 0
checks_ok = 0
cost = 0

for case in CASES:
    doc_type = case["doc_type"]
    result = extract(
        case["text"],
        SCHEMAS[doc_type],
        system=system_prompt(doc_type),
    )
    cost += result.cost_usd
    results = compare(result.parsed.model_dump(mode="json"), case["expected"])
    ok = sum(1 for r in results if r[3])
    checks_total += len(results)
    checks_ok += ok
    print(f"{case['name']}: {ok}/{len(results)}")
    print("   uncertain:", [(u.field, u.reason) for u in result.parsed.uncertain_fields])
    for label, want, got, good in results:
        if not good:
            print(f"    MISMATCH {label}: expected {want!r}, got {got!r}")

print(f"Overall: {checks_ok}/{checks_total} = {100 * checks_ok / checks_total:.0f}%")
print(f"Total cost: ${cost}")