import csv
import io

from fastapi import Response

from io import BytesIO

from fastapi import File, Form, UploadFile
from pypdf import PdfReader

from llm import LLMCallFailed, LLMOutputError
from pipeline import SCHEMAS, process_document

import psycopg
from fastapi import FastAPI, HTTPException

app = FastAPI()
DB = "dbname=rfq_intel"


@app.get("/documents")
def list_documents():
    with psycopg.connect(DB) as conn:
        rows = conn.execute(
            "SELECT d.id, d.name, d.doc_type, d.received_at, "
            "(SELECT count(*) FROM review_flags f WHERE f.document_id = d.id AND NOT f.resolved) "
            "FROM documents d ORDER BY d.id"
        ).fetchall()
    return [
        {"id": r[0], "name": r[1], "doc_type": r[2], "received_at": r[3], "open_flags": r[4]}
        for r in rows
    ]


@app.get("/documents/{document_id}")
def get_document(document_id: int):
    with psycopg.connect(DB) as conn:
        doc = conn.execute(
            "SELECT id, name, doc_type FROM documents WHERE id = %s", (document_id,)
        ).fetchone()
        if doc is None:
            raise HTTPException(status_code=404, detail="Document not found")
        record = conn.execute(
            "SELECT r.data FROM records r JOIN extraction_runs e ON r.run_id = e.id "
            "WHERE e.document_id = %s ORDER BY r.id DESC LIMIT 1",
            (document_id,),
        ).fetchone()
        flags = conn.execute(
            "SELECT id, field, value, message, resolved FROM review_flags "
            "WHERE document_id = %s ORDER BY id",
            (document_id,),
        ).fetchall()
    return {
        "id": doc[0],
        "name": doc[1],
        "doc_type": doc[2],
        "extracted": record[0] if record else None,
        "flags": [
            {"id": f[0], "field": f[1], "value": f[2], "message": f[3], "resolved": f[4]}
            for f in flags
        ],
    }

@app.post("/documents", status_code=201)
def upload_document(doc_type: str = Form(...), file: UploadFile = File(...)):
    if doc_type not in SCHEMAS:
        raise HTTPException(status_code=422, detail="doc_type must be 'rfq' or 'invoice'")
    reader = PdfReader(BytesIO(file.file.read()))
    text = "".join((page.extract_text() or "") + "\n" for page in reader.pages)
    if not text.strip():
        raise HTTPException(status_code=422, detail="No text found. This may be a scanned PDF.")
    try:
        document_id = process_document(file.filename, doc_type, text)
    except LLMOutputError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    except LLMCallFailed:
        raise HTTPException(status_code=503, detail="The AI service is unavailable. Please try again.")
    return {"document_id": document_id}

@app.post("/flags/{flag_id}/resolve")
def resolve_flag(flag_id: int):
    with psycopg.connect(DB) as conn:
        cur = conn.execute("UPDATE review_flags SET resolved = TRUE WHERE id = %s", (flag_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Flag not found")
    return {"flag_id": flag_id, "resolved": True}


@app.post("/documents/{document_id}/approve")
def approve_document(document_id: int):
    with psycopg.connect(DB) as conn:
        open_flags = conn.execute(
            "SELECT count(*) FROM review_flags WHERE document_id = %s AND NOT resolved",
            (document_id,),
        ).fetchone()[0]
        if open_flags > 0:
            raise HTTPException(status_code=409, detail=f"{open_flags} open flag(s) must be resolved first")
        cur = conn.execute(
            "UPDATE records SET approved = TRUE WHERE id = ("
            "SELECT r.id FROM records r JOIN extraction_runs e ON r.run_id = e.id "
            "WHERE e.document_id = %s ORDER BY r.id DESC LIMIT 1)",
            (document_id,),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="No extracted record for this document")
    return {"document_id": document_id, "approved": True}


@app.get("/documents/{document_id}/export")
def export_document(document_id: int, format: str = "json"):
    if format not in ("json", "csv"):
        raise HTTPException(status_code=422, detail="format must be 'json' or 'csv'")
    with psycopg.connect(DB) as conn:
        row = conn.execute(
            "SELECT r.data, r.approved FROM records r JOIN extraction_runs e ON r.run_id = e.id "
            "WHERE e.document_id = %s ORDER BY r.id DESC LIMIT 1",
            (document_id,),
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="No extracted record for this document")
    data, approved = row
    if not approved:
        raise HTTPException(status_code=409, detail="Document is not approved yet")
    if format == "json":
        return data
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["number", "currency", "description", "part_number", "quantity",
                     "unit", "unit_price", "line_total", "material", "tolerance"])
    number = data.get("rfq_number") or data.get("invoice_number")
    for item in data["line_items"]:
        writer.writerow([number, data.get("currency"), item["description"], item["part_number"],
                         item["quantity"], item["unit"], item["unit_price"], item["line_total"],
                         item["material"], item["tolerance"]])
    return Response(
        content=out.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="document_{document_id}.csv"'},
    )