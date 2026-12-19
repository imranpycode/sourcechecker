PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS documents (
    document_id INTEGER PRIMARY KEY,
    title TEXT NOT NULL CHECK(length(trim(title)) BETWEEN 1 AND 200),
    content TEXT NOT NULL CHECK(length(trim(content)) BETWEEN 1 AND 50000),
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS checks (
    check_id INTEGER PRIMARY KEY,
    document_id INTEGER NOT NULL REFERENCES documents(document_id) ON DELETE RESTRICT,
    answer_text TEXT NOT NULL CHECK(length(trim(answer_text)) BETWEEN 1 AND 10000),
    checker_version TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS checks_document_idx ON checks(document_id);
CREATE TABLE IF NOT EXISTS claims (
    claim_id INTEGER PRIMARY KEY,
    check_id INTEGER NOT NULL REFERENCES checks(check_id) ON DELETE CASCADE,
    claim_order INTEGER NOT NULL CHECK(claim_order > 0),
    claim_text TEXT NOT NULL,
    verdict TEXT NOT NULL CHECK(verdict IN ('supported','partially_supported','not_supported','contradicted')),
    evidence_text TEXT,
    reason TEXT NOT NULL,
    off_topic INTEGER NOT NULL DEFAULT 0 CHECK(off_topic IN (0,1)),
    UNIQUE(check_id, claim_order)
);
CREATE TABLE IF NOT EXISTS required_facts (
    required_fact_id INTEGER PRIMARY KEY,
    document_id INTEGER NOT NULL REFERENCES documents(document_id) ON DELETE RESTRICT,
    fact_text TEXT NOT NULL CHECK(length(trim(fact_text)) BETWEEN 1 AND 500),
    UNIQUE(document_id, fact_text)
);
CREATE TABLE IF NOT EXISTS fact_checks (
    check_id INTEGER NOT NULL REFERENCES checks(check_id) ON DELETE CASCADE,
    required_fact_id INTEGER NOT NULL REFERENCES required_facts(required_fact_id) ON DELETE RESTRICT,
    status TEXT NOT NULL CHECK(status IN ('covered','missing','uncertain')),
    reason TEXT NOT NULL,
    PRIMARY KEY(check_id, required_fact_id)
);
CREATE TRIGGER IF NOT EXISTS fact_document_insert
BEFORE INSERT ON fact_checks
WHEN (SELECT document_id FROM checks WHERE check_id=NEW.check_id)
  != (SELECT document_id FROM required_facts WHERE required_fact_id=NEW.required_fact_id)
BEGIN SELECT RAISE(ABORT, 'Required fact and check must belong to the same document'); END;
CREATE TRIGGER IF NOT EXISTS immutable_documents
BEFORE UPDATE ON documents BEGIN SELECT RAISE(ABORT, 'Document snapshots cannot be edited'); END;
CREATE TRIGGER IF NOT EXISTS immutable_facts
BEFORE UPDATE ON required_facts BEGIN SELECT RAISE(ABORT, 'Required facts cannot be edited'); END;
