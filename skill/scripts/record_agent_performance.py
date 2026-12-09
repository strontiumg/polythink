#!/usr/bin/env python3
"""Append independently measured, domain-specific agent performance evidence."""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path, help="JSON file with measured agent performance")
    parser.add_argument("--workspace", type=Path, default=Path.cwd())
    args = parser.parse_args()
    workspace = args.workspace.expanduser().resolve()
    if not workspace.is_dir():
        parser.error(f"Workspace does not exist: {workspace}")
    try:
        payload = json.loads(args.record.expanduser().read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        parser.error(f"Cannot read performance record: {exc}")
    if not isinstance(payload, dict):
        parser.error("Performance record must be a JSON object")
    required = ("agent_id", "domain", "sample_count", "metrics", "measurement_method", "evidence")
    missing = [key for key in required if key not in payload]
    if missing:
        parser.error("Performance record is missing: " + ", ".join(missing))
    if not isinstance(payload["agent_id"], str) or not payload["agent_id"].strip():
        parser.error("agent_id must be a non-empty string")
    if not isinstance(payload["domain"], str) or not payload["domain"].strip():
        parser.error("domain must be a non-empty string")
    if isinstance(payload["sample_count"], bool) or not isinstance(payload["sample_count"], int) or payload["sample_count"] < 1:
        parser.error("sample_count must be a positive integer")
    if not isinstance(payload["metrics"], dict) or not payload["metrics"]:
        parser.error("metrics must be a non-empty object")
    for key, value in payload["metrics"].items():
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            parser.error(f"metric {key!r} must be numeric")
    if not isinstance(payload["evidence"], list) or not payload["evidence"]:
        parser.error("evidence must be a non-empty array of evaluation or outcome references")
    payload["recorded_at_utc"] = datetime.now(timezone.utc).isoformat()
    payload["source_type"] = "independent_measurement"
    root = workspace / ".polythink" / "evolution" / "memory"
    root.mkdir(parents=True, exist_ok=True)
    with (root / "agent-performance.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False) + "\n")
    print(f"Recorded performance evidence for {payload['agent_id']} in {payload['domain']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
