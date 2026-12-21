import llm
from openai import APIConnectionError
import httpx
from schemas import Invoice

class FakeResponse:
    output_parsed = Invoice(
        invoice_number="X1", issue_date=None, due_date=None, seller=None,
        buyer=None, currency=None, line_items=[], subtotal=None,
        tax_amount=None, total=None, payment_terms=None,
    )

    class usage:
        input_tokens = 100
        output_tokens = 50


calls = 0
sleeps = []


def fake_parse(**kwargs):
    global calls
    calls += 1
    if calls <= 2:
        raise APIConnectionError(request=httpx.Request("POST", "https://x"))
    return FakeResponse()


llm.client.responses.parse = fake_parse
llm.time.sleep = lambda s: sleeps.append(s)

result = llm.extract("anything", Invoice, system="test")
print("calls:", calls)
print("waits:", len(sleeps), sleeps)