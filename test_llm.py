import httpx
from openai import APIConnectionError
import pytest

import llm
from schemas import Invoice

class FakeResponse:
    output_parsed = None

    class usage:
        input_tokens = 100
        output_tokens = 50

def test_refusal_raises_clear_error(monkeypatch):
    monkeypatch.setattr(llm.client.responses, "parse", lambda **kwargs: FakeResponse())
    with pytest.raises(llm.LLMOutputError):
        llm.extract("anything", Invoice, system="test") 

class FakeSuccess:
    output_parsed = Invoice(
        invoice_number="X1", issue_date=None, due_date=None, seller=None,
        buyer=None, currency=None, line_items=[], subtotal=None,
        tax_amount=None, total=None, payment_terms=None,
    )

    class usage:
        input_tokens = 100
        output_tokens = 50


def test_retries_then_succeeds(monkeypatch):
    calls = []
    sleeps = []

    def fake_parse(**kwargs):
        calls.append(1)
        if len(calls) <= 2:
            raise APIConnectionError(request=httpx.Request("POST", "https://x"))
        return FakeSuccess()

    monkeypatch.setattr(llm.client.responses, "parse", fake_parse)
    monkeypatch.setattr(llm.time, "sleep", lambda s: sleeps.append(s))

    result = llm.extract("anything", Invoice, system="test")

    assert len(calls) == 3
    assert len(sleeps) == 2
    assert result.parsed.invoice_number == "X1"