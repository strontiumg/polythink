from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class WorkflowSecurityPolicyTests(unittest.TestCase):
    def test_rust_ci_is_read_only_and_never_pushes_to_main(self):
        workflow = (ROOT / ".github/workflows/rust.yml").read_text(encoding="utf-8")
        self.assertNotIn("contents: write", workflow)
        self.assertNotIn("git push", workflow)
        self.assertNotIn("cargo generate-lockfile", workflow)
        self.assertIn("cargo metadata --format-version 1 --locked", workflow)
        self.assertIn("cargo fmt --all -- --check", workflow)

    def test_security_workflow_audits_rust_and_python(self):
        workflow = (ROOT / ".github/workflows/security.yml").read_text(encoding="utf-8")
        self.assertIn("cargo audit --locked", workflow)
        self.assertIn("languages: python,rust", workflow)
        self.assertIn("security-extended", workflow)
        self.assertIn("python security_audit.py --git-history", workflow)

    def test_dependabot_covers_cargo_and_github_actions(self):
        config = (ROOT / ".github/dependabot.yml").read_text(encoding="utf-8")
        self.assertIn("package-ecosystem: cargo", config)
        self.assertIn("package-ecosystem: github-actions", config)
        self.assertGreaterEqual(config.count("interval: weekly"), 2)


if __name__ == "__main__":
    unittest.main()
