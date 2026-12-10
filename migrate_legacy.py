#!/usr/bin/env python3
"""Migrate legacy Multi-Thinker V9-V13 workspace data into PolyThink V14 safely.

By default, this copies shared state from .multi-thinker/ to .polythink/ and
leaves the old tree untouched. Conflicting legacy files are preserved under a
`.from-legacy-multithinker` filename. Native adapter cleanup is optional and
archives only known old skill folders and canonical mt-* agent files.
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
from pathlib import Path


AGENT_STEMS = [p.stem.replace("pt-", "mt-", 1) for p in sorted((Path(__file__).resolve().parent / "agents").glob("pt-*.md"))]


def assert_no_symlink_components(path: Path) -> None:
    """Reject symlinked ancestors and symlinks in an existing destination tree."""
    absolute = path.absolute()
    for candidate in (absolute, *absolute.parents):
        if candidate.is_symlink():
            raise ValueError(f"Refusing symlinked migration/archive path: {candidate}")
    if path.is_dir():
        for child in path.rglob("*"):
            if child.is_symlink():
                raise ValueError(f"Refusing symlink inside migration/archive tree: {child}")

def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def conflict_name(path: Path) -> Path:
    candidate = path.with_name(path.name + ".from-legacy-multithinker")
    index = 2
    while candidate.exists():
        candidate = path.with_name(path.name + f".from-legacy-multithinker-{index}")
        index += 1
    return candidate


def merge_legacy_tree(source: Path, destination: Path, dry_run: bool = False) -> tuple[int, int, int]:
    copied = identical = conflicts = 0
    assert_no_symlink_components(destination)
    if not source.exists():
        return copied, identical, conflicts
    if source.is_symlink() or not source.is_dir():
        raise ValueError(f"Legacy state path must be a real directory: {source}")

    for item in sorted(source.rglob("*")):
        if item.is_symlink():
            continue
        relative = item.relative_to(source)
        target = destination / relative
        if item.is_dir():
            if not dry_run:
                target.mkdir(parents=True, exist_ok=True)
            continue
        if not item.is_file():
            continue
        if target.is_file() and digest(item) == digest(target):
            identical += 1
            continue
        if target.exists():
            target = conflict_name(target)
            conflicts += 1
        if not dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, target)
        copied += 1
    return copied, identical, conflicts


def archive_path(path: Path, dry_run: bool = False) -> Path | None:
    assert_no_symlink_components(path)
    if not path.exists():
        return None
    if path.is_symlink():
        raise ValueError(f"Refusing to archive symlink: {path}")
    target = path.with_name(path.name + ".legacy-backup")
    index = 2
    while target.exists():
        target = path.with_name(path.name + f".legacy-backup-{index}")
        index += 1
    if not dry_run:
        path.rename(target)
    return target


def archive_legacy_adapters(root: Path, home: Path, scope: str, dry_run: bool = False) -> list[Path]:
    base = root if scope == "workspace" else home
    skill_dirs = [
        base / ".claude/skills/multi-thinker",
        base / ".agents/skills/multi-thinker",
        base / ".opencode/skills/multi-thinker",
        base / ".gemini/skills/multi-thinker",
        base / ".gemini/config/skills/multi-thinker",
        base / ".github/skills/multi-thinker",
        base / ".grok/skills/multi-thinker",
        base / ".copilot/skills/multi-thinker",
    ]
    archived: list[Path] = []
    for folder in skill_dirs:
        result = archive_path(folder, dry_run=dry_run)
        if result:
            archived.append(result)

    agent_dirs = [
        (base / ".claude/agents", ".md"),
        (base / ".codex/agents", ".toml"),
        (base / ".agents/agents", ".md"),
        (base / ".opencode/agents", ".md"),
        (base / ".cursor/agents", ".md"),
        (base / ".grok/agents", ".md"),
        (base / ".gemini/agents", ".md"),
        (base / ".github/agents", ".agent.md"),
        (base / ".copilot/agents", ".agent.md"),
        (base / ".gemini/config/agents", ".md"),
    ]
    for directory, suffix in agent_dirs:
        for stem in AGENT_STEMS:
            candidate = directory / f"{stem}{suffix}"
            result = archive_path(candidate, dry_run=dry_run)
            if result:
                archived.append(result)
    return archived


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scope", choices=("workspace", "global"), default="workspace")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Workspace root for workspace scope")
    parser.add_argument("--dry-run", action="store_true", help="Show the migration plan without changing files")
    parser.add_argument("--archive-legacy-adapters", action="store_true", help="After migrating state, archive old skill folders and canonical mt-* agent files")
    args = parser.parse_args()

    home = Path.home().resolve()
    root = args.root.expanduser().resolve() if args.scope == "workspace" else home
    if not root.is_dir():
        parser.error(f"Root is not a directory: {root}")

    source = root / ".multi-thinker"
    destination = root / ".polythink"
    copied, identical, conflicts = merge_legacy_tree(source, destination, args.dry_run)
    mode = "DRY RUN — " if args.dry_run else ""
    print(f"{mode}PolyThink legacy data migration")
    print(f"Source:      {source}")
    print(f"Destination: {destination}")
    print(f"Files copied/preserved: {copied}; identical skipped: {identical}; name conflicts preserved separately: {conflicts}")
    print("The source .multi-thinker directory is left untouched.")

    if args.archive_legacy_adapters:
        archived = archive_legacy_adapters(root, home, args.scope, args.dry_run)
        print(f"Legacy native adapter items archived: {len(archived)}")
        for item in archived:
            print(f"- {item}")
    else:
        print("Legacy native skill folders and agents were not changed. Re-run with --archive-legacy-adapters only after confirming PolyThink is installed and working.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError) as exc:
        raise SystemExit(f"ERROR: {exc}")
