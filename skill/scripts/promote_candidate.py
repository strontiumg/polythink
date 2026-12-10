#!/usr/bin/env python3
"""Promote a reviewed candidate into allowlisted PolyThink package files after explicit approval.

This does not install software or modify operating-system or host-agent services.
"""
from __future__ import annotations

import argparse
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

from evolution_common import load_json, sha256, write_json

ALLOWED_PREFIXES = ("skill/", "agents/", "sdk_runtime/")
ALLOWED_SUFFIXES = {".md", ".py", ".json", ".yaml", ".yml", ".txt", ".csv"}


def safe_relative(value: str) -> Path:
    normalized = value.replace("\\", "/")
    pure = PurePosixPath(normalized)
    if pure.is_absolute() or ".." in pure.parts or not pure.parts:
        raise ValueError(f"Unsafe candidate path: {value!r}")
    if not normalized.startswith(ALLOWED_PREFIXES):
        raise ValueError(f"Candidate path is outside the editable allowlist: {value!r}")
    if Path(normalized).suffix.lower() not in ALLOWED_SUFFIXES:
        raise ValueError(f"Candidate file type is not allowed: {value!r}")
    return Path(*pure.parts)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, required=True, help="Candidate directory with candidate-manifest.json and evaluation-report.json")
    parser.add_argument("--package-root", type=Path, required=True, help="PolyThink source package root containing skill/, agents/, sdk_runtime/")
    parser.add_argument("--approve", action="store_true", help="Explicitly authorize promotion after reviewing the report")
    args = parser.parse_args()
    candidate_dir = args.candidate.expanduser().resolve()
    package_root = args.package_root.expanduser().resolve()
    if not args.approve:
        parser.error("Promotion is disabled by default. Review the candidate and pass --approve explicitly.")
    if candidate_dir == package_root or package_root in candidate_dir.parents:
        parser.error("Keep the candidate in an isolated directory outside the active package root")
    for folder in ("skill", "agents", "sdk_runtime"):
        if not (package_root / folder).is_dir():
            parser.error(f"--package-root is not a PolyThink source package (missing {folder}/)")
    manifest_path = candidate_dir / "candidate-manifest.json"
    report_path = candidate_dir / "evaluation-report.json"
    if manifest_path.is_symlink() or report_path.is_symlink() or not manifest_path.is_file() or not report_path.is_file():
        parser.error("Candidate directory must contain regular, non-symlink candidate-manifest.json and evaluation-report.json files")
    manifest = load_json(manifest_path)
    report = load_json(report_path)
    version_path = package_root / "package-version.json"
    current_version = load_json(version_path).get("version", "14.0.0") if version_path.is_file() else "14.0.0"
    if report.get("verdict") != "PASS" or report.get("promotion_eligible") is not True:
        parser.error("Evaluation report is not PASS / promotion_eligible. Candidate cannot be promoted.")
    if manifest.get("base_version") != current_version or report.get("base_version") != current_version:
        parser.error(f"Candidate base version does not match active package version {current_version!r}")
    candidate_version = str(manifest.get("candidate_version", "")).strip()
    if not candidate_version or candidate_version != report.get("candidate_version"):
        parser.error("candidate_version must be present and match evaluation-report.json")
    if report.get("candidate_manifest_sha256") != sha256(manifest_path):
        parser.error("Candidate manifest changed after evaluation; rerun paired evaluation before promotion")
    changes = manifest.get("changes")
    if not isinstance(changes, list) or not changes:
        parser.error("candidate-manifest.json must contain a non-empty changes array")

    release_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    release_root = package_root / ".polythink" / "evolution" / "releases" / release_id
    if release_root.exists():
        parser.error(f"Release path already exists; refusing to overwrite: {release_root}")
    backup_root = release_root / "backup"
    applied = []
    seen = set()
    for change in changes:
        if not isinstance(change, dict) or not change.get("path") or not change.get("reason"):
            parser.error("Each change must include path and reason")
        relative = safe_relative(str(change["path"]))
        key = relative.as_posix()
        if key in seen:
            parser.error(f"Duplicate candidate path: {key}")
        seen.add(key)
        source = candidate_dir / relative
        destination = package_root / relative
        resolved_source = source.resolve(strict=False)
        resolved_destination = destination.resolve(strict=False)
        if not resolved_source.is_relative_to(candidate_dir) or not resolved_destination.is_relative_to(package_root):
            parser.error(f"Candidate or target path escapes its root: {relative}")
        if source.is_symlink() or not resolved_source.is_file():
            parser.error(f"Candidate file is missing or is a symlink: {source}")
        if destination.exists() and (not destination.is_file() or destination.is_symlink()):
            parser.error(f"Target is not a regular file: {destination}")
        if destination.exists():
            expected_base_hash = change.get("base_sha256")
            if not expected_base_hash or expected_base_hash != sha256(destination):
                parser.error(f"Base file changed since candidate creation, or base_sha256 is missing: {relative}")
            evaluated_hash = (report.get("candidate_file_hashes") or {}).get(key)
            if not evaluated_hash or evaluated_hash != sha256(resolved_source):
                parser.error(f"Candidate file differs from the version benchmarked: {relative}")
            backup = backup_root / relative
            backup.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(destination, backup)
            existed = True
            before_hash = sha256(resolved_destination)
        else:
            if change.get("base_sha256") not in (None, ""):
                parser.error(f"New file must have null/empty base_sha256: {relative}")
            evaluated_hash = (report.get("candidate_file_hashes") or {}).get(key)
            if not evaluated_hash or evaluated_hash != sha256(resolved_source):
                parser.error(f"Candidate file differs from the version benchmarked: {relative}")
            existed = False
            before_hash = None
        applied.append({
            "path": key,
            "reason": str(change["reason"]),
            "existed_before": existed,
            "backup_path": str((backup_root / relative).relative_to(release_root)) if existed else None,
            "before_sha256": before_hash,
            "candidate_sha256": sha256(resolved_source),
        })

    backup_root.mkdir(parents=True, exist_ok=True)
    if version_path.exists():
        shutil.copy2(version_path, backup_root / "package-version.json")
        old_version_hash = sha256(version_path)
    else:
        old_version_hash = None
    try:
        for item in applied:
            relative = Path(item["path"])
            destination = package_root / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            source = candidate_dir / relative
            if not source.resolve(strict=True).is_relative_to(candidate_dir):
                raise RuntimeError(f"Candidate path escaped its root during promotion: {relative}")
            shutil.copy2(source, destination)
        write_json(version_path, {"version": candidate_version, "updated_at_utc": datetime.now(timezone.utc).isoformat(), "promoted_from": current_version, "release_id": release_id})
    except Exception:
        for item in applied:
            destination = package_root / item["path"]
            if item["existed_before"]:
                shutil.copy2(release_root / item["backup_path"], destination)
            elif destination.exists():
                destination.unlink()
        if old_version_hash and (backup_root / "package-version.json").exists():
            shutil.copy2(backup_root / "package-version.json", version_path)
        elif version_path.exists():
            version_path.unlink()
        raise

    receipt = {
        "release_id": release_id,
        "promoted_at_utc": datetime.now(timezone.utc).isoformat(),
        "base_version": current_version,
        "candidate_version": candidate_version,
        "evaluation_report": str(report_path),
        "evaluation_verdict": report["verdict"],
        "changes": applied,
        "package_version_backup_sha256": old_version_hash,
        "rollback_command": f"python3 skill/scripts/rollback_candidate.py --package-root \"{package_root}\" --release-id {release_id}",
    }
    write_json(release_root / "receipt.json", receipt)
    print(f"Promoted {current_version} -> {candidate_version}")
    print(f"Release ID: {release_id}")
    print(f"Receipt: {release_root / 'receipt.json'}")
    print(f"Rollback: python3 skill/scripts/rollback_candidate.py --package-root \"{package_root}\" --release-id {release_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
