#!/usr/bin/env python3
"""Validate PolyThink V14 session artifacts, exchanges, judges, and finalization."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

REQUIRED_FILES = [
    "manifest.json", "plan.md", "debate-log.md", "evidence-ledger.csv",
    "decision-record.md", "final-plan.md", "experiment-log.md", "audit-report.md",
    "alternative-plans.md", "meta-evaluation.md", "plan-history.md",
]
AGENTS = [
    "pt-systems-architect", "pt-research-evidence", "pt-domain-specialist",
    "pt-quantitative-analyst", "pt-user-operator", "pt-red-team",
    "pt-contrarian", "pt-experiment-designer", "pt-risk-auditor",
    "pt-simplicity-optimizer",
]
JUDGES = ["pt-judge-logic", "pt-judge-evidence", "pt-judge-risk"]
META_EVALUATOR = "pt-meta-evaluator"
VALID_STATUSES = {"verified", "supported", "assumption", "disputed", "untested", "falsified"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session", type=Path, help="Path to a session directory")
    parser.add_argument("--complete", action="store_true", help="Require all planned agents, judges, and finalization")
    args = parser.parse_args()
    session = args.session.expanduser().resolve()
    errors: list[str] = []
    warnings: list[str] = []

    for name in REQUIRED_FILES:
        if not (session / name).is_file():
            errors.append(f"Missing file: {name}")

    manifest_path = session / "manifest.json"
    manifest = {}
    if manifest_path.exists():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"Invalid manifest.json: {exc}")

    expected = manifest.get("expected_agents", AGENTS)
    expected_judges = manifest.get("expected_judges", JUDGES)
    rounds_planned = int(manifest.get("rounds_planned", 2))
    completed_by_round = manifest.get("agents_completed_by_round", {})
    judges_completed = set(manifest.get("judges_completed", []))

    if args.complete:
        for round_number in range(1, rounds_planned + 1):
            completed = set(completed_by_round.get(str(round_number), []))
            missing = sorted(set(expected) - completed)
            if missing:
                errors.append(f"Round {round_number} agents not completed: {', '.join(missing)}")
        missing_judges = sorted(set(expected_judges) - judges_completed)
        if missing_judges:
            errors.append("Blind judges not completed: " + ", ".join(missing_judges))
        if manifest.get("status") not in ("completed", "conditional", "no-go"):
            errors.append("Manifest status must be completed, conditional, or no-go")
        if manifest.get("expected_meta_evaluator", META_EVALUATOR) and not manifest.get("meta_evaluator_completed", False):
            errors.append("Meta-Evaluator is not recorded as complete")
        meta_text = (session / "meta-evaluation.md").read_text(encoding="utf-8") if (session / "meta-evaluation.md").exists() else ""
        if len(meta_text.strip()) < 80 or "Adoption recommendation" not in meta_text:
            errors.append("Meta-Evaluation artifact is missing or incomplete")
        final_text = (session / "final-plan.md").read_text(encoding="utf-8") if (session / "final-plan.md").exists() else ""
        if "_Not finalized._" in final_text or len(final_text.strip()) < 100:
            errors.append("Final plan is missing or appears incomplete")
        audit_text = (session / "audit-report.md").read_text(encoding="utf-8") if (session / "audit-report.md").exists() else ""
        for judge in expected_judges:
            if judge not in audit_text:
                errors.append(f"Audit report does not contain judge result: {judge}")

    evidence_path = session / "evidence-ledger.csv"
    if evidence_path.is_file():
        try:
            with evidence_path.open(newline="", encoding="utf-8") as handle:
                reader = csv.DictReader(handle)
                for row_number, row in enumerate(reader, 2):
                    status = (row.get("status") or "").strip().lower()
                    if status and status not in VALID_STATUSES:
                        errors.append(f"Evidence ledger row {row_number}: invalid status '{status}'")
                    if (row.get("claim") or "").strip() and not (row.get("claim_id") or "").strip():
                        errors.append(f"Evidence ledger row {row_number}: claim is missing claim_id")
        except (OSError, csv.Error) as exc:
            errors.append(f"Could not parse evidence-ledger.csv: {exc}")

    checkpoint_path = session / "checkpoint.json"
    if checkpoint_path.exists():
        try:
            checkpoint = json.loads(checkpoint_path.read_text(encoding="utf-8"))
            if checkpoint.get("status") == "completed" and manifest.get("status") not in ("completed", "conditional", "no-go"):
                warnings.append("Checkpoint is completed but manifest status was not finalized")
            if args.complete:
                records = checkpoint.get("debate_records", [])
                expected_rounds = int(manifest.get("rounds_planned", 2))
                expected_ids = set(expected)
                for round_number in range(1, expected_rounds + 1):
                    round_records = [item for item in records if item.get("round") == round_number]
                    recorded_ids = {item.get("agent_id") for item in round_records}
                    missing_ids = sorted(expected_ids - recorded_ids)
                    unknown_ids = sorted({agent_id for agent_id in recorded_ids if agent_id not in expected_ids})
                    if missing_ids:
                        errors.append(f"Checkpoint Round {round_number} missing completed exchanges for: {', '.join(missing_ids)}")
                    if unknown_ids:
                        errors.append(f"Checkpoint Round {round_number} contains unknown agents: {', '.join(unknown_ids)}")
                    if len(round_records) != len(expected_ids):
                        errors.append(f"Checkpoint Round {round_number} should contain exactly {len(expected_ids)} exchanges; found {len(round_records)}")
                    for item in round_records:
                        for field in ("challenge", "lead_reply", "agent_rebuttal", "lead_resolution"):
                            if not item.get(field):
                                errors.append(f"Round {round_number} exchange for {item.get('agent_id', 'unknown')} is missing {field}")
                alternatives = checkpoint.get("alternatives") or {}
                if len(alternatives.get("options", [])) < 2 or not alternatives.get("working_plan_markdown"):
                    errors.append("Checkpoint is missing the alternative-plan comparison or selected working plan")
                if not checkpoint.get("meta_evaluation"):
                    errors.append("Checkpoint is missing the Meta-Evaluator result")
                if not checkpoint.get("plan_history") or int(checkpoint.get("plan_version", -1)) < 0:
                    errors.append("Checkpoint is missing plan version history")
        except json.JSONDecodeError as exc:
            errors.append(f"Invalid checkpoint.json: {exc}")
    elif args.complete:
        warnings.append("No checkpoint.json found; native skill mode may not use SDK checkpointing")

    if errors:
        print("VALIDATION: FAIL")
        for error in errors:
            print(f"- {error}")
        for warning in warnings:
            print(f"WARNING: {warning}")
        return 1

    print("VALIDATION: PASS")
    print(f"Session: {session}")
    print(f"Rounds planned: {rounds_planned}")
    print(f"Judges recorded: {len(judges_completed)}/{len(expected_judges)}")
    print(f"Meta-Evaluator recorded: {'yes' if manifest.get('meta_evaluator_completed') else 'no'}")
    for warning in warnings:
        print(f"WARNING: {warning}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
