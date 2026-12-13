from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "universal_runtime"))
sys.path.insert(0, str(ROOT / "sdk_runtime"))

from polythink_contracts import normalize_task_spec
import run_universal
import run_polythink


class SharedRuntimeContractTests(unittest.TestCase):
    def test_task_spec_matches_shared_fixture(self):
        fixture = json.loads((ROOT / "contracts/v1/task-spec.json").read_text(encoding="utf-8"))
        self.assertEqual(
            normalize_task_spec(fixture["task_spec"]),
            fixture["expected_normalized"],
        )

    def test_task_spec_rejects_empty_objective(self):
        for objective in ("", "   ", None, 42):
            with self.subTest(objective=objective), self.assertRaises(ValueError):
                normalize_task_spec({"objective": objective})

    def test_task_spec_defaults_optional_arrays_and_rejects_wrong_types(self):
        self.assertEqual(
            normalize_task_spec({"objective": "  Keep API stable "}),
            {"objective": "Keep API stable", "success_criteria": [], "constraints": []},
        )
        with self.assertRaises(ValueError):
            normalize_task_spec({"objective": "x", "success_criteria": "not-an-array"})
        with self.assertRaises(ValueError):
            normalize_task_spec({"objective": "x", "constraints": [None]})

    def test_python_runtimes_match_canonical_agent_roster(self):
        fixture = json.loads((ROOT / "contracts/v1/agent-roster.json").read_text(encoding="utf-8"))
        self.assertEqual(run_universal.TASK_AGENTS, fixture["task_agents"])
        self.assertEqual(run_universal.JUDGES, fixture["judges"])
        self.assertEqual(run_universal.META, fixture["meta_evaluator"])
        self.assertEqual([item[0] for item in run_polythink.AGENTS], fixture["task_agents"])
        self.assertEqual([item[0] for item in run_polythink.JUDGES], fixture["judges"])
        self.assertEqual(run_polythink.META_EVALUATOR[0], fixture["meta_evaluator"])


if __name__ == "__main__":
    unittest.main()
