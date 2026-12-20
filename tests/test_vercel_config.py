import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class VercelConfigurationTests(unittest.TestCase):
    def test_frontend_backend_and_route_order(self):
        config = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))
        self.assertEqual(config["services"]["frontend"]["root"], "frontend/")
        self.assertEqual(config["services"]["backend"]["entrypoint"], "backend.api:app")
        self.assertEqual(config["rewrites"][0], {"source": "/api/(.*)", "destination": {"service": "backend"}})
        self.assertEqual(config["rewrites"][1], {"source": "/(.*)", "destination": {"service": "frontend"}})

    def test_runtime_example_data_is_present(self):
        examples = json.loads((ROOT / "examples" / "cases.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(examples), 3)
