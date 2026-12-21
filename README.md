# RFQ Intel

Automated PDF-to-structured-data pipeline for UK industrial distributors. Converts messy supplier quote PDFs into validated, Sage/Cin7-ready records with deterministic math guardrails and full PostgreSQL audit trails.

## Features
- **Structured Extraction:** Extracts line items and quote metadata from unstructured PDFs using LLM APIs.
- **Deterministic Validation:** Enforces strict Pydantic schemas and exact decimal math (`Decimal` / PostgreSQL `NUMERIC`) to eliminate floating-point drift and silent LLM math errors.
- **Review Routing:** Flags low-confidence fields or mismatched line/VAT totals into a `NEEDS_REVIEW` queue instead of corrupting downstream data.
- **Audit Trails:** Persists documents, extraction runs, records, and review flags in PostgreSQL with parameterized SQL throughout.
- **Automated Tests:** Covered by `pytest` verification checks.

## Tech Stack
- **Backend:** Python 3.12+, FastAPI, Pydantic
- **Database:** PostgreSQL (`psycopg`)
- **AI / Extraction:** [OpenAI / Anthropic API]
- **Tooling:** `uv`, `pytest`

## Setup
1. Install `uv` and PostgreSQL.
2. Install dependencies:
   ```bash
   uv sync

```

3. Create the database:
```bash
createdb rfq_intel

```


4. Create your config file and fill in real values:
```bash
cp .env.example .env

```


* `DATABASE_URL`: your PostgreSQL connection string
* `[API_KEY_VAR]`: your LLM provider API key
* `[OTHER_VARS]`: any auth or config variables



## Run

```bash
uv run fastapi dev api.py

```

*(Replace `api.py` with `app/main.py` or your entrypoint filename if different.)*

Interactive docs: `http://127.0.0.1:8000/docs`

## Test

```bash
uv run pytest

```

## Endpoints

| Method | Path | Auth | Description |
| --- | --- | --- | --- |
| `POST` | `/[upload-endpoint]` | [No/Yes] | Upload a supplier quote PDF and run extraction |
| `GET` | `/[records-endpoint]` | [No/Yes] | List extracted quotes and review status |
| `GET` | `/[record-detail-endpoint]` | [No/Yes] | Retrieve line items, totals, and flags for one quote |

## Known Limitations

* Tables are initialized on app startup rather than via versioned Alembic migrations.
* Docker containerization and CI/CD pipelines are planned for the next phase.
* [Add any other known edge case, e.g., single-currency GBP assumption or scanned PDFs requiring OCR.]

```