#!/usr/bin/env python3
"""Build the ChatGPT-importable PolyThink Agent Skill archive."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

REPO = Path(__file__).resolve().parents[1]
SOURCE = REPO / "skill"
OUTPUT = REPO / "dist" / "polythink-chatgpt-import.zip"

with ZipFile(OUTPUT, "w", ZIP_DEFLATED) as archive:
    for path in sorted(SOURCE.rglob("*")):
        if path.is_file():
            archive.write(path, f"skills/polythink/{path.relative_to(SOURCE).as_posix()}")

print(OUTPUT)
