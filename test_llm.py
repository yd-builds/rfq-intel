import httpx
import pytest
from openai import APIConnectionError
from decimal import Decimal

import llm
from schemas import Invoice


class FakeResponse:
    status = "completed"
    incomplete_details = None
    output_parsed = None

    class usage:
        input_tokens = 100
        output_tokens = 50


class FakeSuccess:
    status = "completed"
    incomplete_details = None
    output_parsed = Invoice(
        invoice_number="X1", issue_date=None, due_date=None, seller=None,
        buyer=None, currency=None, line_items=[], subtotal=None,
        tax_amount=None, total=None, payment_terms=None,
        uncertain_fields=[],
    )

    class usage:
        input_tokens = 100
        output_tokens = 50


class FakeIncomplete:
    status = "incomplete"
    output_parsed = None

    class incomplete_details:
        reason = "max_output_tokens"

    class usage:
        input_tokens = 100
        output_tokens = 50


def test_refusal_raises_clean_error(monkeypatch):
    monkeypatch.setattr(llm.client.responses, "parse", lambda **kwargs: FakeResponse())
    with pytest.raises(llm.LLMOutputError):
        llm.extract("anything", Invoice, system="test")


def test_cut_off_answer_gives_clear_error(monkeypatch):
    monkeypatch.setattr(llm.client.responses, "parse", lambda **kwargs: FakeIncomplete())
    with pytest.raises(llm.LLMOutputError) as info:
        llm.extract("anything", Invoice, system="test")
    assert "max_output_tokens" in str(info.value)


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

def test_cached_tokens_are_charged_less():
    assert llm.compute_cost(1000, 0) == Decimal("0.001")
    assert llm.compute_cost(1000, 0, cached_tokens=1000) == Decimal("0.00005")