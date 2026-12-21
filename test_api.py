import io

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg.types.json import Jsonb
from reportlab.pdfgen import canvas

import api
from llm import LLMCallFailed

TEST_DB = "dbname=rfq_intel_test"
client = TestClient(api.app)


@pytest.fixture(autouse=True)
def clean_db(monkeypatch):
    monkeypatch.setattr(api, "DB", TEST_DB)
    with psycopg.connect(TEST_DB) as conn:
        conn.execute("TRUNCATE documents, extraction_runs, records, review_flags RESTART IDENTITY CASCADE")


def seed(with_flag):
    flag_id = None
    with psycopg.connect(TEST_DB) as conn:
        doc_id = conn.execute(
            "INSERT INTO documents (name, doc_type) VALUES ('t.pdf', 'rfq') RETURNING id"
        ).fetchone()[0]
        run_id = conn.execute(
            "INSERT INTO extraction_runs (document_id, model, status) VALUES (%s, 'm', 'ok') RETURNING id",
            (doc_id,),
        ).fetchone()[0]
        conn.execute(
            "INSERT INTO records (run_id, data) VALUES (%s, %s)",
            (run_id, Jsonb({"rfq_number": "R1", "currency": "GBP", "line_items": []})),
        )
        if with_flag:
            flag_id = conn.execute(
                "INSERT INTO review_flags (document_id, field, value, message) "
                "VALUES (%s, 'x', 'y', 'test') RETURNING id",
                (doc_id,),
            ).fetchone()[0]
    return doc_id, flag_id


def make_pdf(text):
    buf = io.BytesIO()
    pdf = canvas.Canvas(buf)
    if text:
        pdf.drawString(50, 800, text)
    pdf.save()
    return buf.getvalue()


def test_missing_document_is_404():
    assert client.get("/documents/999").status_code == 404


def test_bad_doc_type_is_422():
    r = client.post("/documents", data={"doc_type": "banana"},
                    files={"file": ("a.pdf", make_pdf("hi"), "application/pdf")})
    assert r.status_code == 422


def test_scanned_pdf_is_refused():
    r = client.post("/documents", data={"doc_type": "rfq"},
                    files={"file": ("a.pdf", make_pdf(""), "application/pdf")})
    assert r.status_code == 422


def test_upload_success(monkeypatch):
    monkeypatch.setattr(api, "process_document", lambda name, doc_type, text: 42)
    r = client.post("/documents", data={"doc_type": "rfq"},
                    files={"file": ("a.pdf", make_pdf("RFQ-1 test"), "application/pdf")})
    assert r.status_code == 201
    assert r.json() == {"document_id": 42}


def test_ai_outage_becomes_503(monkeypatch):
    def fail(name, doc_type, text):
        raise LLMCallFailed("down")

    monkeypatch.setattr(api, "process_document", fail)
    r = client.post("/documents", data={"doc_type": "rfq"},
                    files={"file": ("a.pdf", make_pdf("RFQ-1 test"), "application/pdf")})
    assert r.status_code == 503


def test_cannot_approve_with_open_flag():
    doc_id, _ = seed(with_flag=True)
    assert client.post(f"/documents/{doc_id}/approve").status_code == 409


def test_cannot_export_unapproved():
    doc_id, _ = seed(with_flag=False)
    assert client.get(f"/documents/{doc_id}/export").status_code == 409


def test_resolve_approve_export_flow():
    doc_id, flag_id = seed(with_flag=True)
    assert client.post(f"/flags/{flag_id}/resolve").status_code == 200
    assert client.post(f"/documents/{doc_id}/approve").status_code == 200
    r = client.get(f"/documents/{doc_id}/export")
    assert r.status_code == 200
    assert r.json()["rfq_number"] == "R1"
    assert client.get(f"/documents/{doc_id}/export?format=csv").status_code == 200