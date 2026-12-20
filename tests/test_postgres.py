import os
import unittest
from unittest.mock import MagicMock, patch

from backend.postgres import PostgresDatabase
from backend.api import create_app


class PostgresConfigurationTests(unittest.TestCase):
    def test_connect_uses_tls_and_no_prepared_statements(self):
        connection = MagicMock()
        with patch("backend.postgres.psycopg.connect", return_value=connection) as connect:
            with PostgresDatabase("postgresql://example").connection():
                pass
        self.assertEqual(connect.call_args.kwargs["sslmode"], "require")
        self.assertIsNone(connect.call_args.kwargs["prepare_threshold"])

    def test_database_url_selects_postgres(self):
        with patch.dict(os.environ, {"DATABASE_URL": "postgresql://example"}):
            self.assertIsInstance(create_app().state.db, PostgresDatabase)

    def test_vercel_requires_database(self):
        with patch.dict(os.environ, {"VERCEL": "1"}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "DATABASE_URL"):
                create_app()


@unittest.skipUnless(os.environ.get("SOURCECHECK_TEST_DATABASE_URL"), "Set SOURCECHECK_TEST_DATABASE_URL to a disposable, migrated PostgreSQL database")
class PostgresIntegrationTests(unittest.TestCase):
    def test_create_read_and_delete(self):
        from backend.checker import check_answer
        db = PostgresDatabase(os.environ["SOURCECHECK_TEST_DATABASE_URL"])
        document = db.create_document("Integration test", "Entry costs $10.", ["Entry costs $10."])
        result = db.save_check(document["document_id"], "Entry costs $10.", check_answer(document["content"], "Entry costs $10.", ["Entry costs $10."]))
        self.assertEqual(result["summary"]["supported"], 1)
        self.assertEqual(result["fact_checks"][0]["status"], "covered")
        self.assertTrue(db.delete_check(result["check_id"]))
        self.assertIsNone(db.get_check(result["check_id"]))
