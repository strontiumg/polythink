#!/usr/bin/env python3
"""Record an observed task outcome for future system learning."""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("outcome", type=Path, help="JSON file containing observed outcome and evidence")
    parser.add_argument("--workspace", type=Path, default=Path.cwd())
    args = parser.parse_args()
    workspace = args.workspace.expanduser().resolve()
    if not workspace.is_dir():
        parser.error(f"Workspace does not exist or is not a directory: {workspace}")
    try:
        payload = json.loads(args.outcome.expanduser().read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        parser.error(f"Cannot read outcome JSON: {exc}")
    required = ["session_id", "task_category", "observed_outcome", "evidence"]
    missing = [key for key in required if not payload.get(key)]
    if missing:
        parser.error("Outcome JSON is missing required fields: " + ", ".join(missing))
    if not isinstance(payload["evidence"], list) or not payload["evidence"]:
        parser.error("evidence must be a non-empty array of references, artifacts, or measurement descriptions")
    if payload["observed_outcome"] not in {"success", "partial", "failure", "unknown"}:
        parser.error("observed_outcome must be success, partial, failure, or unknown")
    payload["recorded_at_utc"] = datetime.now(timezone.utc).isoformat()
    payload["source_type"] = "user_or_external_observation"
    root = workspace / ".polythink" / "evolution" / "memory"
    root.mkdir(parents=True, exist_ok=True)
    with (root / "task-outcomes.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False) + "\n")
    print(f"Recorded observed outcome: {payload['session_id']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
