from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from migrate_legacy import assert_no_symlink_components, merge_legacy_tree


class MigrationSymlinkSafetyTests(unittest.TestCase):
    def test_rejects_symlinked_destination_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "legacy"
            outside = root / "outside"
            source.mkdir()
            outside.mkdir()
            (source / "data.txt").write_text("legacy", encoding="utf-8")
            destination = root / ".polythink"
            destination.symlink_to(outside, target_is_directory=True)

            with self.assertRaises(ValueError):
                merge_legacy_tree(source, destination)
            self.assertEqual(list(outside.iterdir()), [])

    def test_rejects_nested_symlink_in_existing_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            destination = root / ".polythink"
            outside = root / "outside"
            destination.mkdir()
            outside.mkdir()
            (destination / "nested").symlink_to(outside, target_is_directory=True)

            with self.assertRaises(ValueError):
                assert_no_symlink_components(destination)
            self.assertEqual(list(outside.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
