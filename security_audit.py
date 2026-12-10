#!/usr/bin/env python3
"""Dependency-free PolyThink repository security preflight.

Scans the working tree, Git index, and optionally all reachable Git history.
It reports locations and rule names only; it never prints matched secret values.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path
from typing import Iterable

SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("private-key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("github-token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b")),
    ("openai-key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b")),
    ("anthropic-key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b")),
    ("xai-key", re.compile(r"\bxai-[A-Za-z0-9_-]{20,}\b")),
    ("google-api-key", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b")),
    ("aws-access-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("slack-token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("stripe-secret-key", re.compile(r"\b(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{16,}\b")),
    ("npm-token", re.compile(r"\bnpm_[A-Za-z0-9]{30,}\b")),
    ("huggingface-token", re.compile(r"\bhf_[A-Za-z0-9]{30,}\b")),
    ("databricks-token", re.compile(r"\bdapi[0-9a-fA-F]{32,}\b")),
    ("digitalocean-token", re.compile(r"\bdop_v1_[A-Za-z0-9]{30,}\b")),
    ("authorization-header", re.compile(r"(?i)\bAuthorization\s*:\s*(?:Bearer|Basic)\s+[A-Za-z0-9._~+/=-]{20,}")),
    ("credential-url", re.compile(r"https?://[^\s/@:]+:[^\s/@]+@[^\s/]+")),
    ("hardcoded-secret-assignment", re.compile(
        r"(?i)\b(?:api[_-]?key|api[_-]?token|access[_-]?token|refresh[_-]?token|client[_-]?secret|"
        r"aws_secret_access_key|password|secret[_-]?key|private[_-]?key)\b"
        r"\s*[:=]\s*([\"'])(?!YOUR_|your_|<|\$\{|\{)[^\"'\n]{16,}\1"
    )),
)

SENSITIVE_NAMES = (
    re.compile(r"^\.env(?:\..+)?$", re.I),
    re.compile(r"^(?:models\.json|credentials?(?:\..*)?|secrets?(?:\..*)?)$", re.I),
    re.compile(r"^(?:id_rsa|id_ed25519)(?:\.pub)?$", re.I),
    re.compile(r".*\.(?:pem|key|p12|pfx|jks|keystore|p8)$", re.I),
    re.compile(r"^(?:\.npmrc|\.pypirc|\.netrc)$", re.I),
    re.compile(r"^(?:service[-_]account|firebase-adminsdk).*\.json$", re.I),
)
SAFE_ENV_EXAMPLES = {".env.example", ".env.sample", ".env.template"}
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "target", "__pycache__", ".pytest_cache", ".mypy_cache"}

# One historical negative-test fixture is deliberately shaped like a credential URL.
# Allow only that exact synthetic value in this one test source path; all other
# credential-URL matches remain blocking, including in the same file.
SYNTHETIC_CREDENTIAL_FIXTURE_PATH = "crates/polythink-providers/src/lib.rs"
SYNTHETIC_CREDENTIAL_FIXTURE = "https://" + "user" + ":" + "pass" + "@example.com/v1"


def run_git(root: Path, *args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=root, stderr=subprocess.DEVNULL)


def is_ignored(root: Path, rel: str) -> bool:
    try:
        return subprocess.run(
            ["git", "check-ignore", "-q", "--", rel], cwd=root,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
        ).returncode == 0
    except OSError:
        return False


def is_sensitive_name(path: str) -> bool:
    name = Path(path).name
    if name.lower() in SAFE_ENV_EXAMPLES:
        return False
    return any(rx.match(name) for rx in SENSITIVE_NAMES)


def scan_content(path: str, data: bytes) -> list[tuple[str, int]]:
    if b"\x00" in data[:8192]:
        return []
    text = data.decode("utf-8", errors="replace")
    if path == SYNTHETIC_CREDENTIAL_FIXTURE_PATH:
        text = text.replace(SYNTHETIC_CREDENTIAL_FIXTURE, "https://redacted-fixture.invalid")
    findings: list[tuple[str, int]] = []
    for rule, pattern in SECRET_PATTERNS:
        for match in pattern.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            findings.append((rule, line))
    return findings


def walk_files(root: Path) -> Iterable[Path]:
    for path in root.rglob("*"):
        try:
            rel = path.relative_to(root)
        except ValueError:
            continue
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if path.is_symlink():
            yield path
        elif path.is_file():
            yield path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--git-history", action="store_true", help="Scan every reachable Git blob, not just the working tree/index")
    args = parser.parse_args()
    root = args.root.expanduser().resolve()
    if not root.is_dir():
        parser.error(f"Root is not a directory: {root}")

    tracked: set[str] = set()
    try:
        tracked = {p.decode("utf-8", "surrogateescape") for p in run_git(root, "ls-files", "-z").split(b"\0") if p}
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("ERROR: run the security audit inside a Git working tree", file=sys.stderr)
        return 2

    failures: list[str] = []
    warnings: list[str] = []
    for path in walk_files(root):
        rel = path.relative_to(root).as_posix()
        staged_or_tracked = rel in tracked
        ignored = is_ignored(root, rel)
        if path.is_symlink():
            (failures if staged_or_tracked or not ignored else warnings).append(f"{rel}: symlink in repository tree")
            continue
        sensitive = is_sensitive_name(rel)
        if sensitive:
            message = f"{rel}: sensitive filename"
            (failures if staged_or_tracked or not ignored else warnings).append(message)
        try:
            data = path.read_bytes()
        except OSError:
            failures.append(f"{rel}: unreadable file")
            continue
        for rule, line in scan_content(rel, data):
            message = f"{rel}:{line}: {rule}"
            (warnings if ignored and not staged_or_tracked else failures).append(message)

    # Inspect the exact staged index blobs too: a file may have changed after git add.
    try:
        index_entries = run_git(root, "ls-files", "-s", "-z").split(b"\0")
        for entry in index_entries:
            if not entry:
                continue
            meta, raw_path = entry.split(b"\t", 1)
            mode_stage = meta.decode("ascii", "replace").split()
            if len(mode_stage) < 3 or mode_stage[2] != "0":
                continue
            rel = raw_path.decode("utf-8", "surrogateescape")
            blob = subprocess.check_output(["git", "show", f":{rel}"], cwd=root, stderr=subprocess.DEVNULL)
            for rule, line in scan_content(rel, blob):
                failures.append(f"INDEX {rel}:{line}: {rule}")
    except (subprocess.CalledProcessError, ValueError) as exc:
        failures.append(f"Git index scan failed: {type(exc).__name__}")

    if args.git_history:
        try:
            objects = run_git(root, "rev-list", "--objects", "--all").decode("utf-8", "replace").splitlines()
            seen: set[str] = set()
            for record in objects:
                parts = record.split(" ", 1)
                oid = parts[0]
                rel = parts[1] if len(parts) > 1 else "(unknown path)"
                if oid in seen:
                    continue
                seen.add(oid)
                kind = subprocess.check_output(["git", "cat-file", "-t", oid], cwd=root, stderr=subprocess.DEVNULL).decode().strip()
                if kind != "blob":
                    continue
                blob = subprocess.check_output(["git", "cat-file", "blob", oid], cwd=root, stderr=subprocess.DEVNULL)
                if is_sensitive_name(rel):
                    failures.append(f"HISTORY {rel}: sensitive filename in reachable Git history")
                for rule, line in scan_content(rel, blob):
                    failures.append(f"HISTORY {rel}:{line}: {rule}")
        except (subprocess.CalledProcessError, FileNotFoundError) as exc:
            failures.append(f"Git history scan failed: {type(exc).__name__}")

    # Verify that high-risk local configuration patterns are excluded by .gitignore.
    ignore_probes = (
        ".env", ".env.local", "models.json", ".polythink/session.json", "id_rsa",
        "credentials.json", "private.pem", "local.key", ".npmrc", ".netrc", "service-account.json",
    )
    for probe in ignore_probes:
        if not is_ignored(root, probe):
            failures.append(f".gitignore does not exclude {probe}")

    print("PolyThink security preflight")
    print(f"Tracked files: {len(tracked)}")
    print(f"Working-tree findings: {len(failures)} blocking; {len(warnings)} ignored-local warning(s)")
    if args.git_history:
        print("Git history: scanned reachable objects")
    for item in warnings:
        print(f"WARNING: {item}")
    for item in failures:
        print(f"BLOCK: {item}")
    if failures:
        print("RESULT: FAIL — do not publish until all blocking findings are resolved")
        return 1
    print("RESULT: PASS — no blocking credential or repository hygiene findings detected")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
