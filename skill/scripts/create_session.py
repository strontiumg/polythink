#!/usr/bin/env python3
"""Create a structured PolyThink V14 session folder."""
from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path

AGENTS = [
    "pt-systems-architect", "pt-research-evidence", "pt-domain-specialist",
    "pt-quantitative-analyst", "pt-user-operator", "pt-red-team",
    "pt-contrarian", "pt-experiment-designer", "pt-risk-auditor",
    "pt-simplicity-optimizer",
]
JUDGES = ["pt-judge-logic", "pt-judge-evidence", "pt-judge-risk"]
META_EVALUATOR = "pt-meta-evaluator"
MODES = ("FOCUS", "SPRINT", "COUNCIL", "DEEP DIVE", "SDK PERSISTENT")
LEGACY_MODES = {
    "adaptive": "FOCUS",
    "quick": "SPRINT",
    "full v14": "COUNCIL",
    "deep": "DEEP DIVE",
}


def slugify(value: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower()).strip("-")
    return value[:56] or "task"


def parse_mode(value: str) -> str:
    key = value.strip().casefold().replace("_", " ").replace("-", " ")
    aliases = {mode.casefold(): mode for mode in MODES}
    aliases.update(LEGACY_MODES)
    try:
        return aliases[key]
    except KeyError as exc:
        raise argparse.ArgumentTypeError(
            f"choose one of: {', '.join(MODES)}"
        ) from exc


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--title", required=True, help="Short task title")
    parser.add_argument("--workspace", type=Path, default=Path.cwd())
    parser.add_argument("--mode", type=parse_mode, choices=MODES, default="FOCUS")
    args = parser.parse_args()

    workspace = args.workspace.expanduser().resolve()
    if not workspace.exists() or not workspace.is_dir():
        raise SystemExit(f"Workspace is not a directory: {workspace}")
    now = datetime.now(timezone.utc)
    session_id = f"{now.strftime('%Y%m%dT%H%M%SZ')}-{slugify(args.title)}"
    session = workspace / ".polythink" / "sessions" / session_id
    session.mkdir(parents=True, exist_ok=False)

    templates = Path(__file__).resolve().parents[1] / "templates"
    template_map = {
        "plan.md": "plan.md",
        "plan-history.md": "plan-history.md",
        "plan-review.md": "plan-review.md",
        "debate-log.md": "debate-log.md",
        "evidence-ledger.csv": "evidence-ledger.csv",
        "decision-record.md": "decision-record.md",
        "experiment-log.md": "experiment-log.md",
        "audit-report.md": "audit-report.md",
        "alternative-plans.md": "alternative-plans.md",
        "meta-evaluation.md": "meta-evaluation.md",
    }
    for output_name, template_name in template_map.items():
        src = templates / template_name
        (session / output_name).write_text(src.read_text(encoding="utf-8") if src.exists() else "", encoding="utf-8")

    rounds = 1 if args.mode in ("FOCUS", "SPRINT") else (3 if args.mode == "DEEP DIVE" else 2)
    manifest = {
        "schema_version": "2.0",
        "session_id": session_id,
        "title": args.title,
        "created_at_utc": now.isoformat(),
        "version": "14.0.0",
        "mode": args.mode,
        "status": "initialized",
        "lead_identity": "Lead Thinker (root Antigravity agent)",
        "expected_agents": AGENTS,
        "agents_completed_by_round": {str(i): [] for i in range(1, rounds + 1)},
        "expected_judges": JUDGES,
        "judges_completed": [],
        "expected_meta_evaluator": META_EVALUATOR,
        "meta_evaluator_completed": False,
        "evolution_review_requested": False,
        "evolution_review_completed": False,
        "rounds_planned": rounds,
        "plan_version": "v0",
        "context_continuity": "not_started",
        "unresolved_high_severity": [],
    }
    (session / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    checkpoint = {
        "schema_version": "2.0",
        "status": "initialized",
        "task": args.title,
        "rounds_planned": rounds,
        "round_number": 1,
        "current_plan": "",
        "plan_version": 0,
        "plan_history": [],
        "independent_results": {},
        "alternatives": {},
        "debate_records": [],
        "latest_round_records": [],
        "completed_by_round": {str(i): [] for i in range(1, rounds + 1)},
        "context_continuity": "not_started",
        "meta_evaluation": None,
        "evolution_review": None,
    }
    (session / "checkpoint.json").write_text(json.dumps(checkpoint, indent=2) + "\n", encoding="utf-8")
    (session / "final-plan.md").write_text("# Final Plan\n\n_Not finalized._\n", encoding="utf-8")
    print(session)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
