# RFQ Intel

Turns RFQ and invoice PDFs into structured, checked, human-approved data. Built for engineering and industrial suppliers, where the documents are messy and a wrong number costs money.

An LLM fills in a typed form from the document. Code then checks the result and raises plain-English review flags, and nothing can be exported until a person has approved it.

## How it works

1. **Upload** a PDF through the API, with a document type of `rfq` or `invoice`.
2. **Extract text** with pypdf. Scanned PDFs (no text layer) are refused with a clear error and are not sent to the model.
3. **Fill in the form.** The text goes to the model, which returns a Pydantic schema (`schemas.py`). Every field can be `null`, so the model can say "not in the document" and doesn't have to invent a value.
4. **Check in code** (`checks.py`). Flags are raised for invisible junk characters, impossible dates, and totals that don't add up. The model's own list of fields it was unsure about (`uncertain_fields`) also becomes review flags in the same queue.
5. **Save in one transaction** (`db.py`): the document, the run receipt (model, tokens, cost), the extracted record, and any flags. If any part fails, nothing is saved.
6. **Review.** A person resolves flags and approves the document. Approval is blocked while any flag is open.
7. **Export** approved records as JSON or CSV. Unapproved records can't be exported.

## Reliability

- **Retries.** Temporary failures (dropped connection, 429, 5xx) are retried with exponential backoff and random jitter. Permanent ones (bad key, retired model, invalid request) fail immediately.
- **Timeout.** Every API call has a 120 second timeout, because a thinking model can take a while on a long document.
- **Output limit.** Each call is capped at 12,000 output tokens. If the model is cut off, the error names `max_output_tokens` so you know to raise it.
- **Bad output.** A refusal, or an answer that fails schema validation, becomes a clean `LLMOutputError`. It is not retried.
- **Exact money.** Prices and totals use `Decimal` in Python and `NUMERIC` in PostgreSQL, so there's no floating-point drift.
- **Cost tracking.** Every call records input tokens, cached tokens, output tokens and cost. Cached input is priced at the cheaper rate, so cost per document matches what you are actually charged.
- **Two layers of protection.** Field descriptions in the schema steer the model (advice it can ignore). The code checks catch what slips through (rules it can't ignore). A worked example in `prompts.py` stops discount and carriage lines from becoming line items.

## Tech stack

Python 3.12, FastAPI, Pydantic v2, PostgreSQL (psycopg), OpenAI Responses API, uv, pytest.

## Setup

1. Install [uv](https://docs.astral.sh/uv/) and PostgreSQL.
2. Install dependencies:

   ```bash
   uv sync
   ```

3. Create the database and tables:

   ```bash
   createdb rfq_intel
   psql rfq_intel -f schema.sql
   ```

4. Create a `.env` file in the project folder (never commit it):

   ```
   OPENAI_API_KEY=your-key-here
   OPENAI_MODEL=gpt-6.1-terra
   ```

   `OPENAI_MODEL` is the model name. Model names get retired, so check OpenAI's deprecations page if you get a 404. Prices are set in `llm.py` (`PRICES`) and must match the model you choose.

## Run

```bash
uv run fastapi dev api.py
```

Interactive docs: http://127.0.0.1:8000/docs

## Endpoints

There's no authentication yet.

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/documents` | Upload a PDF. Form fields: `doc_type` (`rfq` or `invoice`) and `file`. |
| `GET` | `/documents` | List documents with their count of open flags. |
| `GET` | `/documents/{id}` | The extracted form and its flags. |
| `POST` | `/flags/{id}/resolve` | Mark a flag as handled. |
| `POST` | `/documents/{id}/approve` | Approve a document. Returns 409 while flags are open. |
| `GET` | `/documents/{id}/export?format=json\|csv` | Export an approved record. Returns 409 if not approved. |

## Tests

The 20 unit and API tests fake the model call, so they cost nothing:

```bash
createdb rfq_intel_test
psql rfq_intel_test -f schema.sql
uv run pytest
```

The golden set runs seven known documents (77 field checks) through the real model and scores the output field by field (about one and a half US cents per run):

```bash
uv run python run_golden.py
```

## Project layout

| File | Job |
| --- | --- |
| `schemas.py` | The forms the model fills in (Party, LineItem, Invoice, RFQ) |
| `llm.py` | The model call: retries, timeout, cost, error handling |
| `prompts.py` | The instructions given to the model, including the worked example |
| `checks.py` | Code checks that produce review flags |
| `pipeline.py` | Extract, check and save, as one function |
| `db.py` | Saves a whole extraction in one transaction |
| `api.py` | The web API |
| `schema.sql` | The database tables |
| `golden_set.py`, `run_golden.py` | Sample documents with known answers, and the scorer |
| `scratch/` | Learning experiments, not part of the application |

## Known limitations

- Scanned PDFs are refused. There's no OCR yet.
- No duplicate detection: uploading the same file twice creates two records.
- No authentication on the API.
- The model's temperature can't be set (the current model rejects it), so run-to-run variation is handled by field descriptions and code checks.
- The model's own confidence is an extra signal, not a guarantee: it flagged an ambiguous date in testing but missed an ambiguous VAT amount.
- The golden set is seven short documents. It measures change between versions, not real-world accuracy.
- Tables are created by running `schema.sql`. There's no migration tool.
- Not yet containerised, and there's no CI pipeline.