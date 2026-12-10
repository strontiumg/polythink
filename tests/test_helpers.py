from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class HelperTests(unittest.TestCase):
    def test_create_session_and_validate_incomplete(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run([
                sys.executable, str(ROOT / "skill/scripts/create_session.py"),
                "--title", "Test PolyThink", "--workspace", tmp,
            ], capture_output=True, text=True, check=True)
            session = Path(proc.stdout.strip())
            self.assertTrue((session / "manifest.json").is_file())
            self.assertTrue((session / "checkpoint.json").is_file())
            manifest = json.loads((session / "manifest.json").read_text())
            self.assertEqual(manifest["schema_version"], "2.0")
            self.assertEqual(manifest["mode"], "FOCUS")
            self.assertEqual(manifest["rounds_planned"], 1)
            self.assertEqual(len(manifest["expected_agents"]), 10)
            self.assertEqual(len(manifest["expected_judges"]), 3)
            validation = subprocess.run([
                sys.executable, str(ROOT / "skill/scripts/validate_session.py"), str(session),
            ], capture_output=True, text=True)
            self.assertEqual(validation.returncode, 0, validation.stdout + validation.stderr)

    def test_session_mode_names_and_legacy_aliases(self):
        with tempfile.TemporaryDirectory() as tmp:
            for raw_mode, mode, rounds in (
                ("SPRINT", "SPRINT", 1),
                ("COUNCIL", "COUNCIL", 2),
                ("deep-dive", "DEEP DIVE", 3),
                ("adaptive", "FOCUS", 1),
                ("quick", "SPRINT", 1),
                ("full v14", "COUNCIL", 2),
                ("deep", "DEEP DIVE", 3),
            ):
                proc = subprocess.run([
                    sys.executable, str(ROOT / "skill/scripts/create_session.py"),
                    "--title", f"Mode {raw_mode}", "--workspace", tmp, "--mode", raw_mode,
                ], capture_output=True, text=True, check=True)
                manifest = json.loads((Path(proc.stdout.strip()) / "manifest.json").read_text())
                self.assertEqual(manifest["mode"], mode)
                self.assertEqual(manifest["rounds_planned"], rounds)

    def test_confidence_calibration_rejects_non_probability(self):
        with tempfile.TemporaryDirectory() as tmp:
            forecasts = Path(tmp) / "forecasts.json"
            forecasts.write_text(json.dumps([{"probability": 70, "outcome": 1}]))
            proc = subprocess.run([
                sys.executable, str(ROOT / "skill/scripts/calibrate_confidence.py"), str(forecasts),
            ], capture_output=True, text=True)
            self.assertNotEqual(proc.returncode, 0)

    def test_confidence_calibration_outputs_brier_and_bins(self):
        with tempfile.TemporaryDirectory() as tmp:
            forecasts = Path(tmp) / "forecasts.json"
            forecasts.write_text(json.dumps([
                {"probability": 0.8, "outcome": 1},
                {"probability": 0.2, "outcome": 0},
            ]))
            proc = subprocess.run([
                sys.executable, str(ROOT / "skill/scripts/calibrate_confidence.py"), str(forecasts),
            ], capture_output=True, text=True, check=True)
            payload = json.loads(proc.stdout)
            self.assertEqual(payload["n"], 2)
            self.assertIn("brier_score", payload)
            self.assertEqual(len(payload["reliability_bins"]), 2)


    def test_installer_places_skill_and_all_twenty_five_agent_profiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp) / "workspace"
            workspace.mkdir()
            proc = subprocess.run([
                sys.executable, str(ROOT / "install.py"), "--platform", "antigravity", "--scope", "workspace", "--root", str(workspace),
            ], capture_output=True, text=True, check=True)
            self.assertIn("25 profiles", proc.stdout)
            self.assertTrue((workspace / ".agents/skills/polythink/SKILL.md").is_file())
            self.assertTrue((workspace / ".polythink/universal_runtime/run_universal.py").is_file())
            self.assertTrue((workspace / ".polythink/sdk_runtime/run_polythink.py").is_file())
            self.assertTrue((workspace / ".polythink/integrations/antigravity/README.md").is_file())
            self.assertTrue((workspace / ".agents/skills/polythink/benchmarks/benchmark-suite-v1.json").is_file())
            self.assertTrue((workspace / ".agents/skills/polythink/scripts/evaluate_candidate.py").is_file())
            agent_files = list((workspace / ".agents/agents").glob("*.md"))
            self.assertEqual(len(agent_files), 25)
            self.assertTrue((workspace / ".agents/agents/pt-meta-evaluator.md").is_file())
            self.assertTrue((workspace / ".agents/agents/pt-evolution-lead.md").is_file())
            self.assertTrue((workspace / ".agents/agents/pt-evo-independent-evaluator.md").is_file())

    def test_complete_session_validator_requires_full_exchanges_and_meta_evaluation(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run([
                sys.executable, str(ROOT / "skill/scripts/create_session.py"),
                "--title", "Complete Session Test", "--workspace", tmp,
            ], capture_output=True, text=True, check=True)
            session = Path(proc.stdout.strip())
            manifest_path = session / "manifest.json"
            manifest = json.loads(manifest_path.read_text())
            ids = manifest["expected_agents"]
            rounds = manifest["rounds_planned"]
            manifest["agents_completed_by_round"] = {str(r): ids for r in range(1, rounds + 1)}
            manifest["judges_completed"] = manifest["expected_judges"]
            manifest["meta_evaluator_completed"] = True
            manifest["status"] = "conditional"
            manifest_path.write_text(json.dumps(manifest))
            checkpoint_path = session / "checkpoint.json"
            checkpoint = json.loads(checkpoint_path.read_text())
            checkpoint["status"] = "completed"
            checkpoint["plan_version"] = 1
            checkpoint["plan_history"] = [{"version": 0, "event": "Lead baseline"}, {"version": 1, "event": "Alternative plan selected"}]
            checkpoint["alternatives"] = {
                "options": [{"name": "A"}, {"name": "B"}],
                "working_plan_markdown": "A sufficiently detailed selected working plan.",
            }
            checkpoint["meta_evaluation"] = {"adoption_recommendation": "keep_current"}
            checkpoint["audits"] = [{"judge_id": judge} for judge in manifest["expected_judges"]]
            checkpoint["debate_records"] = [
                {"round": r, "agent_id": agent, "challenge": {"x": 1}, "lead_reply": {"x": 1}, "agent_rebuttal": {"x": 1}, "lead_resolution": {"x": 1}}
                for r in range(1, rounds + 1) for agent in ids
            ]
            checkpoint_path.write_text(json.dumps(checkpoint))
            (session / "final-plan.md").write_text("# Final Plan\n\n" + ("Detailed plan content. " * 8))
            (session / "audit-report.md").write_text("\n".join(manifest["expected_judges"]))
            (session / "meta-evaluation.md").write_text("# Meta-Evaluation\n\n" + ("Process reviewed. " * 8) + "\n**Adoption recommendation:** keep_current")
            (session / "alternative-plans.md").write_text("# Alternative Plan Comparison\n\nTwo options were compared.")
            (session / "plan-history.md").write_text("# Plan Version History\n\n- v0 baseline\n- v1 alternative selected")
            validation = subprocess.run([
                sys.executable, str(ROOT / "skill/scripts/validate_session.py"), str(session), "--complete",
            ], capture_output=True, text=True)
            self.assertEqual(validation.returncode, 0, validation.stdout + validation.stderr)

    def test_evolution_store_and_external_outcome_recording(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            proc = subprocess.run([sys.executable, str(ROOT / "skill/scripts/init_evolution.py"), "--workspace", str(workspace)], capture_output=True, text=True, check=True)
            root = Path(proc.stdout.strip())
            self.assertTrue((root / "memory" / "task-outcomes.jsonl").is_file())
            outcome = workspace / "outcome.json"
            outcome.write_text(json.dumps({
                "session_id": "session-001", "task_category": "testing", "observed_outcome": "success",
                "measured_metrics": {"tests_passed": 10}, "evidence": ["ci://run/123"]
            }))
            subprocess.run([sys.executable, str(ROOT / "skill/scripts/record_outcome.py"), str(outcome), "--workspace", str(workspace)], capture_output=True, text=True, check=True)
            lines = (root / "memory" / "task-outcomes.jsonl").read_text().splitlines()
            self.assertEqual(len(lines), 1)
            self.assertEqual(json.loads(lines[0])["observed_outcome"], "success")

    def test_create_and_finalize_isolated_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp) / "workspace"
            package = Path(tmp) / "package"
            workspace.mkdir()
            for folder in ("skill", "agents", "sdk_runtime"):
                (package / folder).mkdir(parents=True)
            (package / "package-version.json").write_text(json.dumps({"version": "11.0.0"}))
            (package / "agents/agent.md").write_text("baseline role")
            proc = subprocess.run([
                sys.executable, str(ROOT / "skill/scripts/create_candidate.py"),
                "--package-root", str(package), "--workspace", str(workspace),
                "--proposal-id", "EV-TEST-1", "--candidate-version", "11.1.0",
            ], capture_output=True, text=True, check=True)
            candidate = Path(proc.stdout.strip())
            (candidate / "agents/agent.md").write_text("improved role")
            changes = candidate / "changes.json"
            changes.write_text(json.dumps([{"path": "agents/agent.md", "reason": "Fix role ambiguity"}]))
            subprocess.run([
                sys.executable, str(ROOT / "skill/scripts/finalize_candidate.py"),
                "--candidate", str(candidate), "--changes", str(changes)
            ], capture_output=True, text=True, check=True)
            manifest = json.loads((candidate / "candidate-manifest.json").read_text())
            self.assertEqual(len(manifest["changes"]), 1)
            self.assertEqual(manifest["changes"][0]["base_sha256"], hashlib.sha256(b"baseline role").hexdigest())

    def test_candidate_evaluator_passes_paired_improvement(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            cases_base, cases_candidate = [], []
            for split in ("core", "holdout", "regression"):
                for i in range(3):
                    cid = f"{split}-{i}"
                    base = {"case_id": cid, "split": split, "success": True, "quality_score": 80, "critical_errors": 0, "unsupported_claims": 0, "cost_usd": 0.10, "latency_seconds": 10}
                    cand = dict(base)
                    if split == "holdout":
                        cand["quality_score"] = 82
                    cases_base.append(base)
                    cases_candidate.append(cand)
            baseline = folder / "baseline.json"
            candidate = folder / "candidate.json"
            report = folder / "evaluation-report.json"
            candidate_package = folder / "candidate-package"
            (candidate_package / "agents").mkdir(parents=True)
            (candidate_package / "agents" / "test-agent.md").write_text("candidate agent instructions")
            manifest = candidate_package / "candidate-manifest.json"
            manifest.write_text(json.dumps({
                "base_version": "11.0.0", "candidate_version": "11.1.0",
                "changes": [{"path": "agents/test-agent.md", "reason": "Tested improvement"}],
            }))
            common = {"suite_id": "suite-v1", "rubric_version": "rubric-1", "dataset_id": "suite-v1"}
            baseline.write_text(json.dumps({**common, "cases": cases_base}))
            candidate.write_text(json.dumps({**common, "cases": cases_candidate}))
            proc = subprocess.run([
                sys.executable, str(ROOT / "skill/scripts/evaluate_candidate.py"),
                "--baseline", str(baseline), "--candidate", str(candidate),
                "--candidate-manifest", str(manifest), "--base-version", "11.0.0",
                "--candidate-version", "11.1.0", "--output", str(report),
            ], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            payload = json.loads(report.read_text())
            self.assertEqual(payload["verdict"], "PASS")
            self.assertTrue(payload["promotion_eligible"])

    def test_candidate_promotion_requires_approval_and_can_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "package"
            candidate = Path(tmp) / "candidate"
            for folder in ("skill", "agents", "sdk_runtime"):
                (base / folder).mkdir(parents=True, exist_ok=True)
            (base / "skill/SKILL.md").write_text("baseline skill")
            (base / "package-version.json").write_text(json.dumps({"version": "11.0.0"}))
            (candidate / "skill").mkdir(parents=True)
            (candidate / "skill/SKILL.md").write_text("candidate skill")
            (candidate / "candidate-manifest.json").write_text(json.dumps({
                "base_version": "11.0.0", "candidate_version": "11.1.0",
                "changes": [{"path": "skill/SKILL.md", "reason": "Measured improvement", "base_sha256": hashlib.sha256(b"baseline skill").hexdigest()}]
            }))
            cases_base, cases_candidate = [], []
            for split in ("core", "holdout", "regression"):
                for i in range(3):
                    case = {"case_id": f"{split}-{i}", "split": split, "success": True, "quality_score": 80, "critical_errors": 0, "unsupported_claims": 0, "cost_usd": 0.1, "latency_seconds": 10}
                    cases_base.append(case)
                    changed = dict(case)
                    if split == "holdout": changed["quality_score"] = 82
                    cases_candidate.append(changed)
            baseline_results = candidate / "baseline-results.json"
            candidate_results = candidate / "candidate-results.json"
            common = {"suite_id": "suite-v1", "rubric_version": "rubric-1"}
            baseline_results.write_text(json.dumps({**common, "cases": cases_base}))
            candidate_results.write_text(json.dumps({**common, "cases": cases_candidate}))
            subprocess.run([
                sys.executable, str(ROOT / "skill/scripts/evaluate_candidate.py"),
                "--baseline", str(baseline_results), "--candidate", str(candidate_results),
                "--candidate-manifest", str(candidate / "candidate-manifest.json"),
                "--base-version", "11.0.0", "--candidate-version", "11.1.0",
                "--output", str(candidate / "evaluation-report.json"),
            ], capture_output=True, text=True, check=True)
            denied = subprocess.run([
                sys.executable, str(ROOT / "skill/scripts/promote_candidate.py"),
                "--candidate", str(candidate), "--package-root", str(base)
            ], capture_output=True, text=True)
            self.assertNotEqual(denied.returncode, 0)
            promoted = subprocess.run([
                sys.executable, str(ROOT / "skill/scripts/promote_candidate.py"),
                "--candidate", str(candidate), "--package-root", str(base), "--approve"
            ], capture_output=True, text=True, check=True)
            self.assertEqual((base / "skill/SKILL.md").read_text(), "candidate skill")
            release_id = next(line.split(": ", 1)[1] for line in promoted.stdout.splitlines() if line.startswith("Release ID:"))
            (base / "skill/SKILL.md").write_text("later user edit")
            blocked = subprocess.run([
                sys.executable, str(ROOT / "skill/scripts/rollback_candidate.py"),
                "--package-root", str(base), "--release-id", release_id
            ], capture_output=True, text=True)
            self.assertNotEqual(blocked.returncode, 0)
            self.assertIn("changed since promotion", blocked.stderr)
            self.assertEqual((base / "skill/SKILL.md").read_text(), "later user edit")
            (base / "skill/SKILL.md").write_text("candidate skill")
            subprocess.run([
                sys.executable, str(ROOT / "skill/scripts/rollback_candidate.py"),
                "--package-root", str(base), "--release-id", release_id
            ], capture_output=True, text=True, check=True)
            self.assertEqual((base / "skill/SKILL.md").read_text(), "baseline skill")
            self.assertEqual(json.loads((base / "package-version.json").read_text())["version"], "11.0.0")


    def test_record_lesson_requires_provenance_and_writes_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            record = workspace / "lesson.json"
            record.write_text(json.dumps({
                "source_session_id": "session-002", "task_category": "planning",
                "record_type": "lesson", "statement": "Use explicit stop conditions.",
                "evidence": ["artifact://session-002/final-plan.md"],
                "limitations": "Observed in one completed task.", "confidence": 0.7,
                "applies_to": ["planning"],
            }))
            subprocess.run([
                sys.executable, str(ROOT / "skill/scripts/record_lesson.py"), str(record),
                "--workspace", str(workspace),
            ], capture_output=True, text=True, check=True)
            lines = (workspace / ".polythink/evolution/memory/lessons.jsonl").read_text().splitlines()
            payload = json.loads(lines[0])
            self.assertEqual(payload["source_type"], "user_or_external_evidence")
            self.assertEqual(payload["record_type"], "lesson")

    def test_record_agent_performance_requires_independent_measurement(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            record = workspace / "performance.json"
            record.write_text(json.dumps({
                "agent_id": "pt-quantitative-analyst", "domain": "quantitative",
                "sample_count": 5, "metrics": {"verified_calculation_accuracy": 0.96, "critical_misses": 0},
                "measurement_method": "Independent answer-key comparison",
                "evidence": ["artifact://benchmark-run-5/report.json"],
            }))
            subprocess.run([
                sys.executable, str(ROOT / "skill/scripts/record_agent_performance.py"), str(record),
                "--workspace", str(workspace),
            ], capture_output=True, text=True, check=True)
            lines = (workspace / ".polythink/evolution/memory/agent-performance.jsonl").read_text().splitlines()
            payload = json.loads(lines[0])
            self.assertEqual(payload["source_type"], "independent_measurement")
            self.assertEqual(payload["sample_count"], 5)

    def test_sdk_runner_help_does_not_require_sdk_import(self):
        proc = subprocess.run([
            sys.executable, str(ROOT / "sdk_runtime/run_polythink.py"), "--help",
        ], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("--evolution-review", proc.stdout)

    def test_evidence_template_has_expected_columns(self):
        path = ROOT / "skill/templates/evidence-ledger.csv"
        with path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            self.assertIn("claim_id", reader.fieldnames)
            self.assertIn("status", reader.fieldnames)
            self.assertIn("source_or_test", reader.fieldnames)
            self.assertIn("source_url_or_artifact", reader.fieldnames)
            self.assertIn("next_action", reader.fieldnames)


if __name__ == "__main__":
    unittest.main()
