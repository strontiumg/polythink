from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class RebrandAndMigrationTests(unittest.TestCase):
    def test_brand_identity_and_slugs_are_consistent(self):
        metadata = json.loads((ROOT / "package-version.json").read_text())
        self.assertEqual(metadata["name"], "PolyThink")
        self.assertEqual(metadata["version"], "14.0.0")
        self.assertEqual(metadata["tagline"], "Many perspectives. One stronger decision.")
        skill = (ROOT / "skill/SKILL.md").read_text()
        self.assertIn("name: polythink", skill)
        self.assertIn("# PolyThink V14", skill)
        self.assertFalse(any(ROOT.glob("agents/mt-*.md")))
        self.assertEqual(len(list((ROOT / "agents").glob("pt-*.md"))), 25)

    def test_legacy_state_migration_preserves_conflicts_and_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            legacy = root / ".multi-thinker"
            legacy.mkdir()
            (legacy / "history.json").write_text('{"legacy": true}')
            (legacy / "conflict.txt").write_text("old")
            modern = root / ".polythink"
            modern.mkdir()
            (modern / "conflict.txt").write_text("new")

            result = subprocess.run(
                [sys.executable, str(ROOT / "migrate_legacy.py"), "--scope", "workspace", "--root", str(root)],
                capture_output=True, text=True, check=True,
            )
            self.assertIn("migration", result.stdout.lower())
            self.assertEqual((modern / "history.json").read_text(), '{"legacy": true}')
            self.assertEqual((modern / "conflict.txt").read_text(), "new")
            preserved = list(modern.glob("conflict.txt.from-legacy-multithinker*"))
            self.assertEqual(len(preserved), 1)
            self.assertEqual(preserved[0].read_text(), "old")
            self.assertTrue((legacy / "history.json").is_file())

    def test_dry_run_does_not_copy_or_archive_legacy_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            legacy = root / ".multi-thinker"
            legacy.mkdir()
            (legacy / "history.txt").write_text("keep")
            result = subprocess.run(
                [sys.executable, str(ROOT / "migrate_legacy.py"), "--scope", "workspace", "--root", str(root), "--dry-run", "--archive-legacy-adapters"],
                capture_output=True, text=True, check=True,
            )
            self.assertIn("DRY RUN", result.stdout)
            self.assertFalse((root / ".polythink").exists())
            self.assertTrue((legacy / "history.txt").exists())

    def test_archive_only_moves_known_legacy_profiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            legacy_skill = root / ".claude/skills/multi-thinker"
            legacy_skill.mkdir(parents=True)
            (legacy_skill / "SKILL.md").write_text("old skill")
            agents = root / ".claude/agents"
            agents.mkdir(parents=True)
            (agents / "mt-systems-architect.md").write_text("old canonical agent")
            (agents / "mt-custom-user-agent.md").write_text("user agent")
            result = subprocess.run(
                [sys.executable, str(ROOT / "migrate_legacy.py"), "--scope", "workspace", "--root", str(root), "--archive-legacy-adapters"],
                capture_output=True, text=True, check=True,
            )
            self.assertIn("archived", result.stdout.lower())
            self.assertTrue((root / ".claude/skills/multi-thinker.legacy-backup/SKILL.md").is_file())
            self.assertTrue((agents / "mt-systems-architect.md.legacy-backup").is_file())
            self.assertEqual((agents / "mt-custom-user-agent.md").read_text(), "user agent")


if __name__ == "__main__":
    unittest.main()
