from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from security_audit import scan_content


class SecurityAuditTests(unittest.TestCase):
    def run_audit(self, root: Path, *extra: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(ROOT / "security_audit.py"), "--root", str(root), *extra],
            capture_output=True, text=True, check=False,
        )

    def test_clean_repository_passes_and_private_paths_are_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".git").mkdir()
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / ".gitignore").write_text(
                ".env\n.env.*\n!.env.example\nmodels.json\n.polythink/\nid_rsa\ncredentials.json\nprivate.pem\n*.key\n.npmrc\n.netrc\nservice-account*.json\n"
            )
            (root / "README.md").write_text("Safe docs.\n")
            (root / ".env").write_text("OPENAI_API_KEY=ignored-local-test-value\n")
            (root / ".env.example").write_text("OPENAI_API_KEY=YOUR_KEY_HERE\n")
            proc = self.run_audit(root)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("PASS", proc.stdout)
            self.assertIn("WARNING", proc.stdout)

    def test_rust_build_output_is_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / ".gitignore").write_text(
                ".env\n.env.*\n!.env.example\nmodels.json\n.polythink/\nid_rsa\n"
                "credentials.json\nprivate.pem\n*.key\n.npmrc\n.netrc\n"
                "service-account*.json\n/target/\n"
            )
            build_output = root / "target/debug/deps"
            build_output.mkdir(parents=True)
            (build_output / "compiled.bin").write_bytes(b"x" * 1024 * 1024)
            proc = self.run_audit(root)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertNotIn("target/", proc.stdout)

    def test_detects_staged_provider_key_and_private_filename(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / ".gitignore").write_text(".env\n.env.*\nmodels.json\n.polythink/\nid_rsa\ncredentials.json\nprivate.pem\n*.key\n.npmrc\n.netrc\nservice-account*.json\n")
            (root / "config.py").write_text('API_KEY = "sk-' + "A" * 40 + '"\n')
            (root / "id_rsa").write_text("not-a-real-key")
            subprocess.run(["git", "add", "config.py", ".gitignore"], cwd=root, check=True)
            subprocess.run(["git", "add", "-f", "id_rsa"], cwd=root, check=True)
            proc = self.run_audit(root)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("openai-key", proc.stdout)
            self.assertIn("sensitive filename", proc.stdout)

    def test_exact_historical_synthetic_url_fixture_is_allowlisted_only_at_its_test_path(self):
        fixture = "https://" + "user" + ":" + "pass" + "@example.com/v1"
        allowed = scan_content("crates/polythink-providers/src/lib.rs", fixture.encode())
        self.assertNotIn(("credential-url", 1), allowed)

        flagged = scan_content("docs/example.md", fixture.encode())
        self.assertIn(("credential-url", 1), flagged)

        other_credential = "https://" + "someone" + ":" + "non-fixture-secret" + "@example.net/v1"
        flagged_other = scan_content("crates/polythink-providers/src/lib.rs", other_credential.encode())
        self.assertIn(("credential-url", 1), flagged_other)

    def test_history_scan_catches_removed_secret(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=root, check=True)
            (root / ".gitignore").write_text(".env\n.env.*\nmodels.json\n.polythink/\nid_rsa\ncredentials.json\nprivate.pem\n*.key\n.npmrc\n.netrc\nservice-account*.json\n")
            (root / "secret.py").write_text('token = "ghp_' + "A" * 36 + '"\n')
            subprocess.run(["git", "add", "."], cwd=root, check=True)
            subprocess.run(["git", "commit", "-qm", "test"], cwd=root, check=True)
            (root / "secret.py").unlink()
            proc = self.run_audit(root, "--git-history")
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("HISTORY", proc.stdout)


if __name__ == "__main__":
    unittest.main()
