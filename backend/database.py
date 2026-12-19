"""SQLite storage. All writes are atomic and all user values are parameterized."""
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from .checker import summarize


def timestamp():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


class Database:
    def __init__(self, path):
        self.path = Path(path)

    @contextmanager
    def connection(self):
        connection = sqlite3.connect(self.path, timeout=15)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as con:
            con.executescript(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))

    def create_document(self, title, content, facts):
        with self.connection() as con:
            document_id = con.execute("INSERT INTO documents(title,content,created_at) VALUES (?,?,?)", (title, content, timestamp())).lastrowid
            con.executemany("INSERT INTO required_facts(document_id,fact_text) VALUES (?,?)", [(document_id, f) for f in facts])
        return self.get_document(document_id)

    def get_document(self, document_id):
        with self.connection() as con:
            row = con.execute("SELECT * FROM documents WHERE document_id=?", (document_id,)).fetchone()
            if row is None:
                return None
            result = dict(row)
            result["required_facts"] = [dict(r) for r in con.execute("SELECT required_fact_id,fact_text FROM required_facts WHERE document_id=? ORDER BY required_fact_id", (document_id,))]
            return result

    def save_check(self, document_id, answer_text, result):
        with self.connection() as con:
            check_id = con.execute("INSERT INTO checks(document_id,answer_text,checker_version,created_at) VALUES (?,?,?,?)", (document_id, answer_text, result["checker_version"], timestamp())).lastrowid
            con.executemany("INSERT INTO claims(check_id,claim_order,claim_text,verdict,evidence_text,reason,off_topic) VALUES (?,?,?,?,?,?,?)", [
                (check_id, c["claim_order"], c["claim_text"], c["verdict"], c["evidence_text"], c["reason"], int(c["off_topic"])) for c in result["claims"]])
            fact_ids = {r["fact_text"]: r["required_fact_id"] for r in con.execute("SELECT * FROM required_facts WHERE document_id=?", (document_id,))}
            con.executemany("INSERT INTO fact_checks(check_id,required_fact_id,status,reason) VALUES (?,?,?,?)", [
                (check_id, fact_ids[f["fact_text"]], f["status"], f["reason"]) for f in result["fact_checks"]])
        return self.get_check(check_id)

    def get_check(self, check_id):
        with self.connection() as con:
            row = con.execute("SELECT * FROM checks WHERE check_id=?", (check_id,)).fetchone()
            if row is None:
                return None
            result = dict(row)
            result["claims"] = [dict(r) for r in con.execute("SELECT * FROM claims WHERE check_id=? ORDER BY claim_order", (check_id,))]
            for claim in result["claims"]:
                claim["off_topic"] = bool(claim["off_topic"])
            result["summary"] = summarize(result["claims"])
            result["fact_checks"] = [dict(r) for r in con.execute("SELECT f.required_fact_id,f.fact_text,fc.status,fc.reason FROM fact_checks fc JOIN required_facts f USING(required_fact_id) WHERE fc.check_id=? ORDER BY f.required_fact_id", (check_id,))]
        result["document"] = self.get_document(result["document_id"])
        return result

    def list_checks(self, document_id=None, limit=20, offset=0):
        where = "WHERE c.document_id=?" if document_id is not None else ""
        params = [document_id] if document_id is not None else []
        with self.connection() as con:
            total = con.execute(f"SELECT count(*) FROM checks c {where}", params).fetchone()[0]
            rows = con.execute(f"SELECT c.*,d.title FROM checks c JOIN documents d USING(document_id) {where} ORDER BY c.check_id DESC LIMIT ? OFFSET ?", (*params, limit, offset)).fetchall()
            items = []
            for row in rows:
                item = dict(row)
                claims = [dict(r) for r in con.execute("SELECT verdict,off_topic FROM claims WHERE check_id=?", (item["check_id"],))]
                item["summary"] = summarize(claims)
                items.append(item)
        return {"items": items, "total": total, "limit": limit, "offset": offset}

    def delete_check(self, check_id):
        with self.connection() as con:
            return con.execute("DELETE FROM checks WHERE check_id=?", (check_id,)).rowcount > 0
