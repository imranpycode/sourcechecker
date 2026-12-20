"""PostgreSQL implementation for Supabase's transaction pooler."""
from contextlib import contextmanager
import psycopg
from psycopg.rows import dict_row
from .checker import summarize
from .database import timestamp


class PostgresDatabase:
    def __init__(self, url):
        self.url = url

    @contextmanager
    def connection(self):
        # Disable server-side prepared statements for Supabase transaction pooling.
        with psycopg.connect(self.url, row_factory=dict_row, prepare_threshold=None, sslmode="require", connect_timeout=10) as con:
            yield con

    def initialize(self):
        # Run the reviewed migration manually once in the Supabase SQL editor.
        pass

    def create_document(self, title, content, facts):
        with self.connection() as con:
            document_id = con.execute("INSERT INTO public.documents(title,content,created_at) VALUES (%s,%s,%s) RETURNING document_id", (title, content, timestamp())).fetchone()["document_id"]
            with con.cursor() as cursor:
                cursor.executemany("INSERT INTO public.required_facts(document_id,fact_text) VALUES (%s,%s)", [(document_id, fact) for fact in facts])
        return self.get_document(document_id)

    def get_document(self, document_id):
        with self.connection() as con:
            result = con.execute("SELECT * FROM public.documents WHERE document_id=%s", (document_id,)).fetchone()
            if result is None:
                return None
            result["required_facts"] = con.execute("SELECT required_fact_id,fact_text FROM public.required_facts WHERE document_id=%s ORDER BY required_fact_id", (document_id,)).fetchall()
            return result

    def save_check(self, document_id, answer_text, result):
        with self.connection() as con:
            check_id = con.execute("INSERT INTO public.checks(document_id,answer_text,checker_version,created_at) VALUES (%s,%s,%s,%s) RETURNING check_id", (document_id, answer_text, result["checker_version"], timestamp())).fetchone()["check_id"]
            with con.cursor() as cursor:
                cursor.executemany("INSERT INTO public.claims(check_id,claim_order,claim_text,verdict,evidence_text,reason,off_topic) VALUES (%s,%s,%s,%s,%s,%s,%s)", [(check_id,c["claim_order"],c["claim_text"],c["verdict"],c["evidence_text"],c["reason"],int(c["off_topic"])) for c in result["claims"]])
                facts = {r["fact_text"]: r["required_fact_id"] for r in con.execute("SELECT required_fact_id,fact_text FROM public.required_facts WHERE document_id=%s", (document_id,))}
                cursor.executemany("INSERT INTO public.fact_checks(check_id,required_fact_id,status,reason) VALUES (%s,%s,%s,%s)", [(check_id, facts[f["fact_text"]],f["status"],f["reason"]) for f in result["fact_checks"]])
        return self.get_check(check_id)

    def get_check(self, check_id):
        with self.connection() as con:
            result = con.execute("SELECT * FROM public.checks WHERE check_id=%s", (check_id,)).fetchone()
            if result is None:
                return None
            result["claims"] = con.execute("SELECT * FROM public.claims WHERE check_id=%s ORDER BY claim_order", (check_id,)).fetchall()
            for claim in result["claims"]:
                claim["off_topic"] = bool(claim["off_topic"])
            result["summary"] = summarize(result["claims"])
            result["fact_checks"] = con.execute("SELECT f.required_fact_id,f.fact_text,fc.status,fc.reason FROM public.fact_checks fc JOIN public.required_facts f USING(required_fact_id) WHERE fc.check_id=%s ORDER BY f.required_fact_id", (check_id,)).fetchall()
        result["document"] = self.get_document(result["document_id"])
        return result

    def list_checks(self, document_id=None, limit=20, offset=0):
        where = "WHERE c.document_id=%s" if document_id is not None else ""
        params = [document_id] if document_id is not None else []
        with self.connection() as con:
            total = con.execute(f"SELECT count(*) AS count FROM public.checks c {where}", params).fetchone()["count"]
            items = con.execute(f"SELECT c.*,d.title FROM public.checks c JOIN public.documents d USING(document_id) {where} ORDER BY c.check_id DESC LIMIT %s OFFSET %s", (*params,limit,offset)).fetchall()
            for item in items:
                item["summary"] = summarize(con.execute("SELECT verdict,off_topic FROM public.claims WHERE check_id=%s", (item["check_id"],)).fetchall())
        return {"items": items, "total": total, "limit": limit, "offset": offset}

    def delete_check(self, check_id):
        with self.connection() as con:
            return con.execute("DELETE FROM public.checks WHERE check_id=%s", (check_id,)).rowcount > 0
