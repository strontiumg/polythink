#!/usr/bin/env python3
"""Initialize persistent PolyThink Evolution Engine storage."""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=Path.cwd())
    args = parser.parse_args()
    workspace = args.workspace.expanduser().resolve()
    if not workspace.is_dir():
        parser.error(f"Workspace does not exist or is not a directory: {workspace}")
    root = workspace / ".polythink" / "evolution"
    for folder in ["memory", "proposals", "benchmarks", "runs", "releases", "quarantine"]:
        (root / folder).mkdir(parents=True, exist_ok=True)
    registry_path = root / "registry.json"
    if not registry_path.exists():
        registry = {
            "schema_version": "1.0",
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
            "active_package_version": "14.0.0",
            "last_evaluated_version": None,
            "promoted_releases": [],
            "note": "Registry tracks candidate evolution. It does not grant permission to edit or deploy production changes.",
        }
        registry_path.write_text(json.dumps(registry, indent=2) + "\n", encoding="utf-8")
    for filename in ["task-outcomes.jsonl", "lessons.jsonl", "agent-performance.jsonl", "evolution-events.jsonl"]:
        path = root / "memory" / filename
        path.touch(exist_ok=True)
    print(root)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
