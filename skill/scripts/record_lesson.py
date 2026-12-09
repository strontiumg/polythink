#!/usr/bin/env python3
"""Store a provenance-bearing learning record without treating speculation as fact."""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

ALLOWED_TYPES = {"observation", "hypothesis", "verified_fact", "lesson", "failure", "forecast", "outcome"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path, help="JSON file with a provenance-bearing learning record")
    parser.add_argument("--workspace", type=Path, default=Path.cwd())
    args = parser.parse_args()
    workspace = args.workspace.expanduser().resolve()
    if not workspace.is_dir():
        parser.error(f"Workspace does not exist: {workspace}")
    try:
        payload = json.loads(args.record.expanduser().read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        parser.error(f"Cannot read learning record: {exc}")
    if not isinstance(payload, dict):
        parser.error("Learning record must be a JSON object")
    required = ("source_session_id", "task_category", "record_type", "statement", "evidence", "limitations")
    missing = [key for key in required if not payload.get(key)]
    if missing:
        parser.error("Learning record is missing: " + ", ".join(missing))
    if payload["record_type"] not in ALLOWED_TYPES:
        parser.error("record_type must be one of: " + ", ".join(sorted(ALLOWED_TYPES)))
    if not isinstance(payload["evidence"], list) or not payload["evidence"]:
        parser.error("evidence must be a non-empty array of source or artifact references")
    confidence = payload.get("confidence")
    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1:
        parser.error("confidence must be a number between 0 and 1")
    applies_to = payload.get("applies_to", [])
    if not isinstance(applies_to, list) or not all(isinstance(item, str) for item in applies_to):
        parser.error("applies_to must be an array of strings")
    payload["recorded_at_utc"] = datetime.now(timezone.utc).isoformat()
    payload["source_type"] = "user_or_external_evidence"
    root = workspace / ".polythink" / "evolution" / "memory"
    root.mkdir(parents=True, exist_ok=True)
    with (root / "lessons.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False) + "\n")
    print(f"Recorded {payload['record_type']} from session {payload['source_session_id']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
