import logging
import os
import random
import time
from dataclasses import dataclass
from decimal import Decimal
from pydantic import BaseModel, ValidationError
from dotenv import load_dotenv
from openai import APIConnectionError, APIStatusError, OpenAI, OpenAIError

load_dotenv()
log = logging.getLogger(__name__)

MODEL = os.environ["OPENAI_MODEL"]
client = OpenAI(timeout=120.0, max_retries=0)

PRICES: dict[str, tuple[Decimal, Decimal, Decimal]] = {
    MODEL: (Decimal("1.00"), Decimal("0.05"), Decimal("5.00")),
}

class LLMCallFailed(Exception):
    """Network/API failure after retries were exhausted or not allowed."""


class LLMOutputError(Exception):
    """Call succeeded but gave no usable parsed output (e.g. a refusal)."""


@dataclass
class CallResult:
    parsed: BaseModel
    input_tokens: int
    output_tokens: int
    cost_usd: Decimal
    latency_s: float
    cached_tokens: int = 0


def should_retry(exc: OpenAIError) -> bool:
    # APITimeoutError is a subclass of APIConnectionError
    if isinstance(exc, APIConnectionError):
        return True
    if isinstance(exc, APIStatusError):
        return exc.status_code == 429 or exc.status_code >= 500
    return False


def backoff_delay(attempt: int, base: float = 1.0, cap: float = 20.0) -> float:
    return random.uniform(0, min(cap, base * 2**attempt))


def compute_cost(input_tokens: int, output_tokens: int, cached_tokens: int = 0) -> Decimal:
    input_price, cached_price, output_price = PRICES[MODEL]
    uncached = input_tokens - cached_tokens
    return (
        uncached * input_price + cached_tokens * cached_price + output_tokens * output_price
    ) / Decimal("1000000")


def extract(text: str, schema: type[BaseModel], system: str, max_attempts: int = 4) -> CallResult:
    for attempt in range(max_attempts):
        started = time.perf_counter()
        try:
            resp = client.responses.parse(
                model=MODEL,
                input=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": text},
                ],
                text_format=schema,
                max_output_tokens=12000,
            )
        except ValidationError as exc:
            raise LLMOutputError(f"Model output failed validation: {exc}") from exc
        except OpenAIError as exc:
            last_try = attempt == max_attempts - 1
            if last_try or not should_retry(exc):
                raise LLMCallFailed(str(exc)) from exc
            delay = backoff_delay(attempt)
            log.warning("attempt %d failed (%s); retrying in %.1fs", attempt + 1, type(exc).__name__, delay)
            time.sleep(delay)
            continue

        latency = time.perf_counter() - started
        if resp.status == "incomplete":
            reason = resp.incomplete_details.reason if resp.incomplete_details else "unknown"
            raise LLMOutputError(
                f"Response was cut off before it finished (reason: {reason}). "
                "Consider raising max_output_tokens."
            )
        if resp.output_parsed is None:
            raise LLMOutputError("No parsed output (possible refusal)")
        in_tok, out_tok = resp.usage.input_tokens, resp.usage.output_tokens
        details = getattr(resp.usage, "input_tokens_details", None)
        cached = getattr(details, "cached_tokens", 0) or 0
        cost = compute_cost(in_tok, out_tok, cached)
        log.info(
            "llm ok model=%s in=%d cached=%d out=%d cost=$%s latency=%.2fs",
            MODEL, in_tok, cached, out_tok, cost, latency,
        )
        return CallResult(resp.output_parsed, in_tok, out_tok, cost, latency, cached)
    raise LLMCallFailed("unreachable")