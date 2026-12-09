#!/usr/bin/env python3
"""Finalize the changed-file manifest for an isolated candidate directory."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

from evolution_common import load_json, sha256, write_json

ALLOWED_PREFIXES = ("skill/", "agents/", "sdk_runtime/")
ALLOWED_SUFFIXES = {".md", ".py", ".json", ".yaml", ".yml", ".txt", ".csv"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--changes", type=Path, required=True, help="JSON array of {path, reason}")
    args = parser.parse_args()
    candidate_dir = args.candidate.expanduser().resolve()
    manifest_path = candidate_dir / "candidate-manifest.json"
    inventory_path = candidate_dir / "baseline-inventory.json"
    baseline_root = candidate_dir / ".baseline"
    if not manifest_path.is_file() or not inventory_path.is_file() or not baseline_root.is_dir():
        parser.error("Candidate directory is missing candidate-manifest.json, baseline-inventory.json, or .baseline/")
    manifest = load_json(manifest_path)
    inventory = load_json(inventory_path)
    change_items = load_json(args.changes)
    if not isinstance(change_items, list) or not change_items:
        parser.error("--changes must be a non-empty JSON array")
    finalized = []
    seen = set()
    for item in change_items:
        if not isinstance(item, dict) or not item.get("path") or not item.get("reason"):
            parser.error("Each change must include path and reason")
        raw = str(item["path"]).replace("\\", "/")
        rel = PurePosixPath(raw)
        if rel.is_absolute() or ".." in rel.parts or not rel.parts or not raw.startswith(ALLOWED_PREFIXES):
            parser.error(f"Path is not permitted: {raw}")
        key = rel.as_posix()
        if key in seen:
            parser.error(f"Duplicate path: {key}")
        seen.add(key)
        if Path(key).suffix.lower() not in ALLOWED_SUFFIXES:
            parser.error(f"Candidate file type is not allowed: {key}")
        candidate_file = candidate_dir / Path(*rel.parts)
        baseline_file = baseline_root / Path(*rel.parts)
        resolved_candidate = candidate_file.resolve(strict=False)
        resolved_baseline = baseline_file.resolve(strict=False)
        if not resolved_candidate.is_relative_to(candidate_dir) or not resolved_baseline.is_relative_to(baseline_root):
            parser.error(f"Candidate or baseline path escapes its isolated directory: {key}")
        if candidate_file.is_symlink() or not resolved_candidate.is_file():
            parser.error(f"Candidate file is missing or is a symlink: {candidate_file}")
        if not baseline_file.is_file():
            if key in inventory:
                parser.error(f"Baseline inventory and baseline copy disagree for {key}")
            base_hash = None
        else:
            base_hash = sha256(resolved_baseline)
            if inventory.get(key) != base_hash:
                parser.error(f"Baseline snapshot does not match inventory for {key}")
            if sha256(resolved_candidate) == base_hash:
                parser.error(f"Listed file has not changed: {key}")
        finalized.append({"path": key, "reason": str(item["reason"]), "base_sha256": base_hash})
    manifest["changes"] = finalized
    manifest["finalized_at_utc"] = datetime.now(timezone.utc).isoformat()
    write_json(manifest_path, manifest)
    print(f"Finalized {len(finalized)} changed files: {manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
