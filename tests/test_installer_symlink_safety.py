from __future__ import annotations

import tempfile
import unittest
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from install import assert_safe_destination


class InstallerSymlinkSafetyTests(unittest.TestCase):
    def test_rejects_symlinked_destination_parent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            workspace = root / "workspace"
            outside = root / "outside"
            workspace.mkdir()
            outside.mkdir()
            (workspace / ".polythink").symlink_to(outside, target_is_directory=True)

            with self.assertRaises(ValueError):
                assert_safe_destination(workspace / ".polythink" / "agents", workspace)
            self.assertEqual(list(outside.iterdir()), [])

    def test_rejects_symlink_nested_in_existing_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            destination = root / "install"
            outside = root / "outside"
            destination.mkdir()
            outside.mkdir()
            (destination / "agents").symlink_to(outside, target_is_directory=True)

            with self.assertRaises(ValueError):
                assert_safe_destination(destination, root)
            self.assertEqual(list(outside.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
