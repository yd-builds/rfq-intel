CREATE TABLE IF NOT EXISTS documents (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    doc_type TEXT NOT NULL,
    raw_text TEXT,
    received_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS extraction_runs (
    id SERIAL PRIMARY KEY,
    document_id INTEGER NOT NULL REFERENCES documents(id),
    model TEXT NOT NULL,
    input_tokens INTEGER,
    output_tokens INTEGER,
    cost_usd NUMERIC(10, 6),
    status TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS records (
    id SERIAL PRIMARY KEY,
    run_id INTEGER NOT NULL REFERENCES extraction_runs(id),
    data JSONB NOT NULL
);

CREATE TABLE IF NOT EXISTS review_flags (
    id SERIAL PRIMARY KEY,
    document_id INTEGER NOT NULL REFERENCES documents(id),
    field TEXT NOT NULL,
    value TEXT,
    message TEXT NOT NULL,
    resolved BOOLEAN NOT NULL DEFAULT FALSE
);

ALTER TABLE records ADD COLUMN IF NOT EXISTS approved BOOLEAN NOT NULL DEFAULT FALSE;