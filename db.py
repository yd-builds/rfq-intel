import psycopg
from psycopg.types.json import Jsonb
from llm import MODEL, CallResult

def save_extraction(
    name: str, doc_type: str, raw_text: str, result: CallResult, flags: list[dict]) -> int:
    with psycopg.connect("dbname=rfq_intel") as conn:
        cur = conn.cursor()

        cur.execute(
            "INSERT INTO documents (name, doc_type, raw_text) VALUES (%s, %s, %s) RETURNING id",
            (name, doc_type, raw_text),
        )
        document_id = cur.fetchone()[0]

        cur.execute(
            "INSERT INTO extraction_runs (document_id, model, input_tokens, output_tokens, cost_usd, status) "
            "VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
            (document_id, MODEL, result.input_tokens, result.output_tokens, result.cost_usd, "ok"),
        )
        run_id = cur.fetchone()[0]

        cur.execute(
            "INSERT INTO records (run_id, data) VALUES (%s, %s)",
            (run_id, Jsonb(result.parsed.model_dump(mode="json"))),
        ) 

        for flag in flags:
            cur.execute(
                "INSERT INTO review_flags (document_id, field, value, message) VALUES (%s, %s, %s, %s)",
                (document_id, flag["field"], flag["value"], flag["message"]),
            )
        return document_id

