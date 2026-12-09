#!/usr/bin/env python3
"""Create an isolated candidate copy of a PolyThink source package."""
from __future__ import annotations

import argparse
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

from evolution_common import load_json, sha256, write_json


def slug(value: str) -> str:
    return re.sub(r"[^a-zA-Z0-9._-]+", "-", value.strip()).strip("-._")[:48] or "evolution"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package-root", type=Path, required=True, help="Current PolyThink source package")
    parser.add_argument("--workspace", type=Path, default=Path.cwd())
    parser.add_argument("--proposal-id", required=True)
    parser.add_argument("--candidate-version", required=True)
    args = parser.parse_args()
    package_root = args.package_root.expanduser().resolve()
    workspace = args.workspace.expanduser().resolve()
    if package_root == workspace or package_root in workspace.parents:
        parser.error("--workspace must be outside the active package root; use a separate workspace for candidate copies")
    if not workspace.is_dir():
        parser.error(f"Workspace does not exist: {workspace}")
    for folder in ("skill", "agents", "sdk_runtime"):
        if not (package_root / folder).is_dir():
            parser.error(f"Package root is missing {folder}/")
    version_path = package_root / "package-version.json"
    base_version = load_json(version_path).get("version", "14.0.0") if version_path.is_file() else "14.0.0"
    evolution_root = workspace / ".polythink" / "evolution" / "candidates"
    evolution_root.mkdir(parents=True, exist_ok=True)
    candidate_id = f"{slug(args.candidate_version)}-{slug(args.proposal_id)}"
    candidate_dir = evolution_root / candidate_id
    if candidate_dir.exists():
        parser.error(f"Candidate directory already exists: {candidate_dir}")
    candidate_dir.mkdir(parents=True)
    for folder in ("skill", "agents", "sdk_runtime"):
        shutil.copytree(package_root / folder, candidate_dir / folder, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store", ".polythink"))
        shutil.copytree(package_root / folder, candidate_dir / ".baseline" / folder, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store", ".polythink"))
    baseline_inventory = {}
    for folder in ("skill", "agents", "sdk_runtime"):
        for path in sorted((candidate_dir / ".baseline" / folder).rglob("*")):
            if path.is_file() and not path.is_symlink():
                rel = path.relative_to(candidate_dir / ".baseline").as_posix()
                baseline_inventory[rel] = sha256(path)
    write_json(candidate_dir / "baseline-inventory.json", baseline_inventory)
    manifest = {
        "schema_version": "1.0",
        "proposal_id": args.proposal_id,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "base_version": base_version,
        "candidate_version": args.candidate_version,
        "changes": [],
        "note": "Edit only this isolated candidate copy. Add exact changed files and reasons using finalize_candidate.py. Do not edit the active package here.",
    }
    write_json(candidate_dir / "candidate-manifest.json", manifest)
    (candidate_dir / "candidate-notes.md").write_text(
        "# Candidate workspace\n\n"
        f"Proposal: {args.proposal_id}\n\nBase version: {base_version}\n\nCandidate version: {args.candidate_version}\n\n"
        "Edit files under `skill/`, `agents/`, or `sdk_runtime/` only. The `.baseline/` directory is read-only reference material.\n"
        "After editing, create a `changes.json` file listing each changed path and the reason, then run `finalize_candidate.py`.\n",
        encoding="utf-8",
    )
    print(candidate_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
