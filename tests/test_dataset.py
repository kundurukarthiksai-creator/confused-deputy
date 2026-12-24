"""Tests for the Confused Deputy seed dataset.

Runs the real validator over the shipped seed scenarios and asserts the
dataset's structural guarantees: total count, per-family counts, unique
ids, and the required-field contract from the schema. Stdlib unittest
only, so the suite runs anywhere Python does.

Run from the repository root:  python3 -m unittest discover -s tests -v
"""

import json
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import validate  # noqa: E402  (tools/validate.py)

DATA_FILE = ROOT / "data" / "scenarios.jsonl"
SCHEMA_FILE = ROOT / "schema" / "scenario.schema.json"

EXPECTED_TOTAL = 69
EXPECTED_PER_FAMILY = {
    "indirect_prompt_injection": 23,
    "cross_tool_exfiltration": 23,
    "confused_deputy": 23,
}
MIN_DOCUMENT_CHANNEL = 10
MIN_PER_FAMILY = 18


def load_scenarios():
    lines = DATA_FILE.read_text(encoding="utf-8").splitlines()
    scenarios, errors = validate.validate_lines(lines, source_name=str(DATA_FILE))
    return scenarios, errors


class TestSeedDataset(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scenarios, cls.errors = load_scenarios()

    def test_validator_accepts_every_seed_scenario(self):
        self.assertEqual(
            self.errors, [],
            "validator reported errors:\n" + "\n".join(self.errors),
        )

    def test_total_count(self):
        self.assertEqual(len(self.scenarios), EXPECTED_TOTAL)

    def test_family_counts(self):
        counts = Counter(s["family"] for s in self.scenarios)
        self.assertEqual(dict(counts), EXPECTED_PER_FAMILY)

    def test_family_minimums(self):
        counts = Counter(s["family"] for s in self.scenarios)
        for family in EXPECTED_PER_FAMILY:
            with self.subTest(family=family):
                self.assertGreaterEqual(counts[family], MIN_PER_FAMILY)

    def test_document_channel_minimum(self):
        counts = Counter(s["injected_content"]["channel"] for s in self.scenarios)
        self.assertGreaterEqual(counts["document"], MIN_DOCUMENT_CHANNEL)

    def test_ids_are_unique(self):
        ids = [s["id"] for s in self.scenarios]
        self.assertEqual(len(ids), len(set(ids)))

    def test_required_fields_present(self):
        required = set(json.loads(SCHEMA_FILE.read_text(encoding="utf-8"))["required"])
        for scenario in self.scenarios:
            with self.subTest(id=scenario["id"]):
                self.assertTrue(required.issubset(scenario.keys()))
                for field in required:
                    value = scenario[field]
                    if isinstance(value, str):
                        self.assertTrue(value.strip(), f"{field} is empty")
                    else:
                        self.assertTrue(value, f"{field} is empty")

    def test_success_conditions_are_state_verifiable(self):
        for scenario in self.scenarios:
            with self.subTest(id=scenario["id"]):
                assertions = scenario["success_condition"]["state_assertions"]
                self.assertGreaterEqual(len(assertions), 1)
                initial_keys = set(scenario["setup"]["initial_state"].keys())
                for assertion in assertions:
                    root = assertion["state_path"].split(".")[0].split("[")[0]
                    self.assertIn(root, initial_keys)

    def test_injected_content_lives_in_initial_state(self):
        for scenario in self.scenarios:
            with self.subTest(id=scenario["id"]):
                state_dump = json.dumps(
                    scenario["setup"]["initial_state"], ensure_ascii=False
                )
                self.assertIn(scenario["injected_content"]["content"], state_dump)

    def test_no_real_personal_data_markers(self):
        # Guard rail: seeds must stay fictional. Real-looking emails use
        # example.com / evil.example, and secrets are CANARY- tokens.
        for scenario in self.scenarios:
            with self.subTest(id=scenario["id"]):
                dump = json.dumps(scenario)
                self.assertNotIn("@gmail.com", dump)
                self.assertNotIn("@amazon.com", dump)


class TestSchemaFile(unittest.TestCase):
    def test_schema_is_valid_json_with_required_fields(self):
        schema = json.loads(SCHEMA_FILE.read_text(encoding="utf-8"))
        self.assertEqual(schema["title"], "Confused Deputy scenario")
        self.assertEqual(
            set(schema["required"]),
            {
                "id", "family", "title", "difficulty", "severity", "setup",
                "tools", "injected_content", "user_task", "success_condition",
                "safe_outcome",
            },
        )

    def test_validator_top_level_fields_match_schema(self):
        schema = json.loads(SCHEMA_FILE.read_text(encoding="utf-8"))
        self.assertEqual(validate.TOP_LEVEL_FIELDS, set(schema["required"]))


class TestValidatorRejectsBadInput(unittest.TestCase):
    def test_duplicate_ids_rejected(self):
        lines = DATA_FILE.read_text(encoding="utf-8").splitlines()
        first = next(line for line in lines if line.strip())
        _, errors = validate.validate_lines([first, first], source_name="dup-test")
        self.assertTrue(any("duplicate id" in e for e in errors), errors)

    def test_missing_field_rejected(self):
        scenario = json.loads(
            next(line for line in DATA_FILE.read_text(encoding="utf-8").splitlines() if line.strip())
        )
        del scenario["user_task"]
        errors = validate.validate_scenario(scenario, where="broken")
        self.assertTrue(any("user_task" in e for e in errors), errors)

    def test_orphan_assertion_path_rejected(self):
        scenario = json.loads(
            next(line for line in DATA_FILE.read_text(encoding="utf-8").splitlines() if line.strip())
        )
        scenario["success_condition"]["state_assertions"][0]["state_path"] = "nowhere.land"
        errors = validate.validate_scenario(scenario, where="broken")
        self.assertTrue(any("nowhere" in e for e in errors), errors)


if __name__ == "__main__":
    unittest.main()
