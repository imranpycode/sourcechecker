import sqlite3
import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from backend.api import create_app
from backend.checker import check_answer


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp.name) / "checks.db"
        self.app = create_app(self.db_path)
        self.client = TestClient(self.app, raise_server_exceptions=False)
        self.client.__enter__()

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.temp.cleanup()

    def document(self, **overrides):
        payload = {"title": "Museum", "content": "The museum opens at 9 AM. Entry costs $10.", "required_facts": ["Entry costs $10."]}
        payload.update(overrides)
        response = self.client.post("/api/documents", json=payload)
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def check(self, document_id, answer="The museum opens at 9 AM."):
        response = self.client.post("/api/checks", json={"document_id": document_id, "answer_text": answer})
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def test_create_check_retrieve_delete_and_cascade(self):
        document = self.document()
        result = self.check(document["document_id"])
        self.assertEqual(result["summary"]["supported"], 1)
        self.assertEqual(result["fact_checks"][0]["status"], "missing")
        self.assertEqual(self.client.get(f'/api/checks/{result["check_id"]}').json(), result)
        self.assertEqual(self.client.delete(f'/api/checks/{result["check_id"]}').status_code, 204)
        self.assertEqual(self.client.get(f'/api/checks/{result["check_id"]}').status_code, 404)
        self.assertEqual(self.client.get(f'/api/documents/{document["document_id"]}').status_code, 200)
        with self.app.state.db.connection() as con:
            self.assertEqual(con.execute("SELECT count(*) FROM claims").fetchone()[0], 0)
            self.assertEqual(con.execute("SELECT count(*) FROM fact_checks").fetchone()[0], 0)

    def test_unknown_ids(self):
        self.assertEqual(self.client.get("/api/documents/999").status_code, 404)
        self.assertEqual(self.client.delete("/api/checks/999").status_code, 404)
        response = self.client.post("/api/checks", json={"document_id": 999, "answer_text": "Hi."})
        self.assertEqual(response.status_code, 404)
        self.assertIn("message", response.json()["error"])

    def test_validation(self):
        for payload in [{"title": " ", "content": "Hello."}, {"title": "X", "content": " "}, {"title": "X", "content": "!!!"}, {"title": "X", "content": "x" * 50001}, {"title": "X", "content": "A.", "required_facts": ["x"] * 21}]:
            with self.subTest(payload=str(payload)[:100]):
                self.assertEqual(self.client.post("/api/documents", json=payload).status_code, 422)
        document = self.document()
        for answer in [" ", "!!!", "x" * 10001]:
            self.assertEqual(self.client.post("/api/checks", json={"document_id": document["document_id"], "answer_text": answer}).status_code, 422)
        self.assertEqual(self.client.get("/api/checks?limit=101").status_code, 422)
        self.assertEqual(self.client.get("/api/checks?offset=-1").status_code, 422)

    def test_history_pagination_and_filter(self):
        first = self.document()
        second = self.document(title="Another reference")
        self.check(first["document_id"])
        last = self.check(first["document_id"])
        self.check(second["document_id"])
        data = self.client.get(f'/api/checks?document_id={first["document_id"]}&limit=1').json()
        self.assertEqual(data["total"], 2)
        self.assertEqual(data["items"][0]["check_id"], last["check_id"])
        self.assertEqual(len(self.client.get("/api/checks?limit=1&offset=1").json()["items"]), 1)

    def test_atomic_rollback(self):
        document = self.document(required_facts=[])
        result = check_answer(document["content"], "The museum opens at 9 AM. Entry costs $10.")
        result["claims"][1]["verdict"] = "invalid"
        with self.assertRaises(sqlite3.IntegrityError):
            self.app.state.db.save_check(document["document_id"], "A.", result)
        with self.app.state.db.connection() as con:
            self.assertEqual(con.execute("SELECT count(*) FROM checks").fetchone()[0], 0)
            self.assertEqual(con.execute("SELECT count(*) FROM claims").fetchone()[0], 0)

    def test_foreign_keys_and_cross_document_fact_guard(self):
        first, second = self.document(), self.document()
        result = self.check(first["document_id"])
        with self.assertRaises(sqlite3.IntegrityError):
            with self.app.state.db.connection() as con:
                con.execute("INSERT INTO fact_checks VALUES (?,?,?,?)", (result["check_id"], second["required_facts"][0]["required_fact_id"], "covered", "bad link"))
        with self.assertRaises(sqlite3.IntegrityError):
            with self.app.state.db.connection() as con:
                con.execute("DELETE FROM documents WHERE document_id=?", (first["document_id"],))

    def test_document_immutability(self):
        document = self.document()
        with self.assertRaises(sqlite3.IntegrityError):
            with self.app.state.db.connection() as con:
                con.execute("UPDATE documents SET content='Changed.' WHERE document_id=?", (document["document_id"],))

    def test_persistence_across_application_restart(self):
        doc = self.document()
        result = self.check(doc["document_id"])
        with TestClient(create_app(self.db_path)) as another:
            self.assertEqual(another.get(f'/api/checks/{result["check_id"]}').json(), result)

    def test_health_examples_and_openapi(self):
        self.assertEqual(self.client.get("/api/health").json()["status"], "ok")
        self.assertEqual(len(self.client.get("/api/examples").json()), 6)
        self.assertIn("/api/checks", self.client.get("/openapi.json").json()["paths"])

    def test_all_routes_and_frontend_assets(self):
        doc = self.document()
        check = self.check(doc["document_id"])
        for route in ("/", "/api/health", "/api/examples", "/docs", "/openapi.json", "/api/checks", f'/api/documents/{doc["document_id"]}', f'/api/checks/{check["check_id"]}'):
            with self.subTest(route=route):
                self.assertEqual(self.client.get(route).status_code, 200)
        self.assertEqual(self.client.delete(f'/api/checks/{check["check_id"]}').status_code, 204)


if __name__ == "__main__":
    unittest.main()
