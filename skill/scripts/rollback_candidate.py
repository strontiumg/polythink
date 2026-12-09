#!/usr/bin/env python3
"""Roll back a promoted PolyThink release using its recorded backup."""
from __future__ import annotations

import argparse
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

from evolution_common import load_json, write_json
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
    if not release_root.resolve(strict=False).is_relative_to(package_root):
        parser.error("Release path escapes package root")
    receipt_path = release_root / "receipt.json"
    if not receipt_path.is_file():
        parser.error(f"Unknown release ID or missing receipt: {args.release_id}")
    receipt = load_json(receipt_path)
    if receipt.get("rolled_back_at_utc"):
        parser.error("This release has already been rolled back")
    changes = receipt.get("changes", [])
    if not isinstance(changes, list) or not changes:
        parser.error("Release receipt has no valid changes array")
    for item in reversed(changes):
        try:
            relative = safe_relative(str(item.get("path", "")))
        except ValueError as exc:
            parser.error(f"Unsafe path in release receipt: {exc}")
        target = package_root / relative
        if not target.resolve(strict=False).is_relative_to(package_root) or target.is_symlink():
            parser.error(f"Rollback target escapes package root or is a symlink: {target}")
        if item.get("existed_before"):
            backup_relative = item.get("backup_path")
            if not isinstance(backup_relative, str) or Path(backup_relative).is_absolute() or ".." in Path(backup_relative).parts:
                parser.error("Unsafe backup path in release receipt")
            backup = release_root / backup_relative
            if not backup.resolve(strict=False).is_relative_to(release_root) or backup.is_symlink() or not backup.is_file():
                parser.error(f"Backup is missing or unsafe; refusing partial rollback: {backup}")
    for item in reversed(changes):
        relative = safe_relative(str(item["path"]))
        target = package_root / relative
        if item.get("existed_before"):
            backup = release_root / item["backup_path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(backup, target)
        elif target.exists():
            target.unlink()
    version_backup = release_root / "backup" / "package-version.json"
    version_path = package_root / "package-version.json"
    if version_backup.is_file():
        shutil.copy2(version_backup, version_path)
    else:
        version_path.unlink(missing_ok=True)
    receipt["rolled_back_at_utc"] = datetime.now(timezone.utc).isoformat()
    write_json(receipt_path, receipt)
    print(f"Rolled back release {args.release_id}; restored version {receipt.get('base_version')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
