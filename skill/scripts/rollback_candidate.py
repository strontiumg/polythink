#!/usr/bin/env python3
"""Roll back a promoted PolyThink release using its recorded backup."""
from __future__ import annotations

import argparse
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

from evolution_common import load_json, sha256, write_json
from promote_candidate import safe_relative


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package-root", type=Path, required=True)
    parser.add_argument("--release-id", required=True)
    args = parser.parse_args()
    package_root = args.package_root.expanduser().resolve()
    if not re.fullmatch(r"[0-9]{8}T[0-9]{12}Z", args.release_id):
        parser.error("Invalid release ID format")
    release_root = package_root / ".polythink" / "evolution" / "releases" / args.release_id
    if release_root.is_symlink() or not release_root.resolve(strict=False).is_relative_to(package_root):
        parser.error("Release path escapes package root")
    receipt_path = release_root / "receipt.json"
    if receipt_path.is_symlink() or not receipt_path.is_file():
        parser.error(f"Unknown release ID or missing receipt: {args.release_id}")
    receipt = load_json(receipt_path)
    if not isinstance(receipt, dict):
        parser.error("Release receipt must be a JSON object")
    if receipt.get("release_id") != args.release_id:
        parser.error("Release receipt does not match the requested release ID")
    if receipt.get("rolled_back_at_utc"):
        parser.error("This release has already been rolled back")
    changes = receipt.get("changes", [])
    if not isinstance(changes, list) or not changes:
        parser.error("Release receipt has no valid changes array")
    version_path = package_root / "package-version.json"
    if version_path.is_symlink() or not version_path.is_file():
        parser.error("Active package version is missing or unsafe; refusing rollback")
    current_version = load_json(version_path)
    if not isinstance(current_version, dict):
        parser.error("Active package version must be a JSON object")
    if (
        current_version.get("release_id") != args.release_id
        or current_version.get("version") != receipt.get("candidate_version")
    ):
        parser.error("Active package has changed since this release; refusing to overwrite newer work")
    for item in reversed(changes):
        if not isinstance(item, dict) or not isinstance(item.get("existed_before"), bool):
            parser.error("Release receipt contains an invalid change entry")
        try:
            relative = safe_relative(str(item.get("path", "")))
        except ValueError as exc:
            parser.error(f"Unsafe path in release receipt: {exc}")
        target = package_root / relative
        if not target.resolve(strict=False).is_relative_to(package_root) or target.is_symlink() or not target.is_file():
            parser.error(f"Rollback target escapes package root or is a symlink: {target}")
        candidate_hash = item.get("candidate_sha256")
        if not isinstance(candidate_hash, str) or sha256(target) != candidate_hash:
            parser.error(f"Rollback target changed since promotion; refusing to overwrite: {target}")
        if item.get("existed_before"):
            before_hash = item.get("before_sha256")
            backup_relative = item.get("backup_path")
            if (
                not isinstance(before_hash, str)
                or not isinstance(backup_relative, str)
                or Path(backup_relative).is_absolute()
                or ".." in Path(backup_relative).parts
            ):
                parser.error("Unsafe backup path in release receipt")
            backup = release_root / backup_relative
            if not backup.resolve(strict=False).is_relative_to(release_root) or backup.is_symlink() or not backup.is_file():
                parser.error(f"Backup is missing or unsafe; refusing partial rollback: {backup}")
            if sha256(backup) != before_hash:
                parser.error(f"Backup hash does not match the release receipt: {backup}")
    version_backup = release_root / "backup" / "package-version.json"
    version_backup_hash = receipt.get("package_version_backup_sha256")
    if version_backup_hash is not None:
        if (
            not isinstance(version_backup_hash, str)
            or version_backup.is_symlink()
            or not version_backup.is_file()
            or sha256(version_backup) != version_backup_hash
        ):
            parser.error("Package version backup is missing or does not match the release receipt")
    for item in reversed(changes):
        relative = safe_relative(str(item["path"]))
        target = package_root / relative
        if item.get("existed_before"):
            backup = release_root / item["backup_path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(backup, target)
        elif target.exists():
            target.unlink()
    if version_backup_hash is not None:
        shutil.copy2(version_backup, version_path)
    else:
        version_path.unlink(missing_ok=True)
    receipt["rolled_back_at_utc"] = datetime.now(timezone.utc).isoformat()
    write_json(receipt_path, receipt)
    print(f"Rolled back release {args.release_id}; restored version {receipt.get('base_version')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
