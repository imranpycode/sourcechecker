import json
from pathlib import Path
import subprocess
import sys
import unittest
from backend.checker import check_answer, sentences

ROOT = Path(__file__).resolve().parents[1]


class CheckerTests(unittest.TestCase):
    def test_all_original_examples(self):
        for case in json.loads((ROOT / "examples/cases.json").read_text()):
            with self.subTest(case=case["name"]):
                result = check_answer(case["reference"], case["answer"], case.get("required_facts"))
                self.assertEqual([c["verdict"] for c in result["claims"]], case["expected"])
                self.assertEqual([c["claim_order"] for c in result["claims"]], list(range(1, len(case["expected"]) + 1)))
                self.assertTrue(all(c["reason"] for c in result["claims"]))

    def test_exact_evidence_retains_original_case(self):
        result = check_answer("The Library opens at 8 AM.", "the library   opens at 8 am!")
        self.assertEqual(result["claims"][0]["verdict"], "supported")
        self.assertEqual(result["claims"][0]["evidence_text"], "The Library opens at 8 AM.")

    def test_unmentioned_claim_has_no_evidence(self):
        result = check_answer("The library opens at 8 AM.", "The library offers printing.")
        self.assertIsNone(result["claims"][0]["evidence_text"])
        self.assertFalse(result["claims"][0]["off_topic"])

    def test_subject_changes_are_not_support(self):
        result = check_answer("Alice paid $10.", "Bob paid $10.")
        self.assertEqual(result["claims"][0]["verdict"], "not_supported")

    def test_negation_conflict(self):
        result = check_answer("Parking is available.", "Parking is not available.")
        self.assertEqual(result["claims"][0]["verdict"], "contradicted")

    def test_numbers_and_units(self):
        for reference, answer, expected in [("Entry costs $10.", "Entry costs $20.", "contradicted"),
                                             ("Entry costs 10 dollars.", "Entry costs 10 euros.", "not_supported"),
                                             ("Capacity is at least 10.", "Capacity is at least 20.", "not_supported")]:
            with self.subTest(answer=answer):
                self.assertEqual(check_answer(reference, answer)["claims"][0]["verdict"], expected)

    def test_conflicting_reference_requires_review(self):
        result = check_answer("Entry costs $10. Entry costs $20.", "Entry costs $10.")
        self.assertEqual(result["claims"][0]["verdict"], "not_supported")
        self.assertIn("both matching and conflicting", result["claims"][0]["reason"])

    def test_decimal_and_abbreviation_sentence_splitting(self):
        text = "Dr. Chen paid $10.50. The gate opens at 9 AM."
        self.assertEqual(sentences(text), ["Dr. Chen paid $10.50.", "The gate opens at 9 AM."])
        self.assertEqual(check_answer(text, text)["summary"]["supported"], 2)

    def test_empty_and_oversized_inputs(self):
        for reference, answer in [("", "A."), ("A.", "  "), ("!!!", "A."), ("A.", "x" * 10001), ("x" * 50001, "A.")]:
            with self.subTest(reference=reference[:10]):
                with self.assertRaises(ValueError):
                    check_answer(reference, answer)

    def test_required_facts_covered_missing_uncertain(self):
        result = check_answer("The museum opens at 9 AM. Entry costs $10.", "The museum opens at 9 AM.",
                              ["The museum opens at 9 AM.", "Entry costs $10.", "Parking is free."])
        self.assertEqual([f["status"] for f in result["fact_checks"]], ["covered", "missing", "uncertain"])

    def test_fact_paraphrase_is_uncertain_and_conflict_is_missing(self):
        result = check_answer("Entry costs $10.", "The entry price is ten dollars.", ["Entry costs $10."])
        self.assertEqual(result["fact_checks"][0]["status"], "uncertain")
        result = check_answer("Entry costs $10.", "Entry costs $20.", ["Entry costs $10."])
        self.assertEqual(result["fact_checks"][0]["status"], "missing")

    def test_required_facts_validation_and_deduplication(self):
        result = check_answer("Entry costs $10.", "Entry costs $10.", ["Entry costs $10.", "entry costs $10!"])
        self.assertEqual(len(result["fact_checks"]), 1)
        with self.assertRaises(ValueError):
            check_answer("A.", "A.", ["x"] * 21)

    def test_equivalent_number_format_is_not_a_conflict(self):
        result = check_answer("Entry costs $10.", "Entry costs $10.00.")
        self.assertNotEqual(result["claims"][0]["verdict"], "contradicted")

    def test_large_repeated_document(self):
        result = check_answer("The door is open. " * 2500, "The door is open. " * 500)
        self.assertEqual(result["summary"]["supported"], 500)

    def test_partial_prefix_with_conflicting_source_is_not_supported(self):
        result = check_answer("Entry costs $10. Entry costs $20.", "Entry costs $10 and includes a gift.")
        self.assertEqual(result["claims"][0]["verdict"], "not_supported")

    def test_compound_and_clock_format(self):
        result = check_answer("The library opens at 9:00 AM and closes at 5 PM.", "The library opens at 9 AM. The library closes at 5 PM.")
        self.assertEqual([c["verdict"] for c in result["claims"]], ["supported", "supported"])
        self.assertTrue(all(c["evidence_text"] == "The library opens at 9:00 AM and closes at 5 PM." for c in result["claims"]))

    def test_compound_answer_with_missing_fact(self):
        result = check_answer("The library offers free Wi-Fi.", "The library offers free Wi-Fi and free printing.")
        self.assertEqual(result["claims"][0]["verdict"], "partially_supported")
        self.assertIn("printing", result["claims"][0]["reason"])

    def test_quoted_sentence_boundaries_and_list(self):
        self.assertEqual(sentences('"Entry is free."\n- Parking is available.'), ['"Entry is free."', 'Parking is available.'])

    def test_cli_json_and_missing_file(self):
        result = subprocess.run([sys.executable, "cli.py", "--reference", "examples/reference.txt", "--answer", "examples/answer.txt", "--json"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["summary"]["total"], 4)
        bad = subprocess.run([sys.executable, "cli.py", "--reference", "nonexistent.txt", "--answer", "examples/answer.txt"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(bad.returncode, 2)
        self.assertIn("Error:", bad.stderr)


if __name__ == "__main__":
    unittest.main()
