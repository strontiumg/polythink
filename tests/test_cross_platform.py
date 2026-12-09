from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import tomllib
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class MockProviderHandler(BaseHTTPRequestHandler):
    calls = 0
    paths: list[str] = []
    lock = threading.Lock()

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        _body = self.rfile.read(length)
        with self.lock:
            type(self).calls += 1
            type(self).paths.append(self.path)
        if self.path.endswith("/messages"):
            payload = {
                "id": "msg_mock", "type": "message", "role": "assistant", "model": "mock-anthropic",
                "content": [{"type": "text", "text": "MOCK VERIFIED RESPONSE"}],
                "stop_reason": "end_turn", "usage": {"input_tokens": 3, "output_tokens": 5},
            }
        else:
            payload = {
                "id": "chatcmpl_mock", "object": "chat.completion", "model": "mock-openai",
                "choices": [{"index": 0, "message": {"role": "assistant", "content": "MOCK VERIFIED RESPONSE"}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 3, "completion_tokens": 5, "total_tokens": 8},
            }
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, _fmt, *_args):
        return


class CrossPlatformTests(unittest.TestCase):
    def test_all_native_adapters_install_without_shared_cursor_conflict(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp) / "workspace"
            workspace.mkdir()
            result = subprocess.run([
                sys.executable, str(ROOT / "install.py"), "--platform", "all",
                "--scope", "workspace", "--root", str(workspace),
            ], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

            expected = {
                ".claude/skills/polythink/SKILL.md": True,
                ".claude/agents/pt-systems-architect.md": True,
                ".agents/skills/polythink/SKILL.md": True,
                ".agents/agents/pt-systems-architect.md": True,
                ".codex/agents/pt-systems-architect.toml": True,
                ".opencode/agents/pt-systems-architect.md": True,
                ".cursor/agents/pt-systems-architect.md": True,
                ".grok/agents/pt-systems-architect.md": True,
                ".grok/skills/polythink/SKILL.md": True,
                ".polythink/grok-pack/README.md": True,
                ".polythink/universal_runtime/run_universal.py": True,
                ".polythink/sdk_runtime/run_polythink.py": True,
                ".polythink/agents/pt-systems-architect.md": True,
                ".polythink/manual-chat/LEAD-BOOTSTRAP.md": True,
                ".gemini/skills/polythink/SKILL.md": True,
                ".gemini/agents/pt-systems-architect.md": True,
                ".github/skills/polythink/SKILL.md": True,
                ".github/agents/pt-systems-architect.agent.md": True,
            }
            for relative in expected:
                self.assertTrue((workspace / relative).is_file(), relative)

            for folder in (".claude/agents", ".agents/agents", ".opencode/agents", ".cursor/agents", ".grok/agents", ".gemini/agents"):
                self.assertEqual(len(list((workspace / folder).glob("*.md"))), 25, folder)
            self.assertEqual(len(list((workspace / ".github/agents").glob("*.agent.md"))), 25)
            gemini_profile = (workspace / ".gemini/agents/pt-systems-architect.md").read_text(encoding="utf-8")
            self.assertIn("kind: local", gemini_profile)
            copilot_profile = (workspace / ".github/agents/pt-systems-architect.agent.md").read_text(encoding="utf-8")
            self.assertIn("name:", copilot_profile)
            self.assertIn("description:", copilot_profile)
            codex_agents = list((workspace / ".codex/agents").glob("*.toml"))
            self.assertEqual(len(codex_agents), 25)
            parsed = tomllib.loads(codex_agents[0].read_text(encoding="utf-8"))
            self.assertIn("name", parsed)
            self.assertIn("description", parsed)
            self.assertIn("developer_instructions", parsed)

    def test_each_installer_target_writes_native_agent_format(self):
        cases = {
            "claude-code": (".claude/agents", ".md"),
            "codex": (".codex/agents", ".toml"),
            "antigravity": (".agents/agents", ".md"),
            "opencode": (".opencode/agents", ".md"),
            "cursor": (".cursor/agents", ".md"),
            "grok": (".cursor/agents", ".md"),
            "gemini-cli": (".gemini/agents", ".md"),
            "github-copilot": (".github/agents", ".agent.md"),
            "generic": (".polythink/portable-agents", ".md"),
        }
        for platform, (folder, suffix) in cases.items():
            with self.subTest(platform=platform), tempfile.TemporaryDirectory() as tmp:
                workspace = Path(tmp) / "workspace"
                workspace.mkdir()
                proc = subprocess.run([
                    sys.executable, str(ROOT / "install.py"), "--platform", platform,
                    "--scope", "workspace", "--root", str(workspace),
                ], capture_output=True, text=True)
                self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                files = list((workspace / folder).glob(f"*{suffix}"))
                self.assertEqual(len(files), 25)

    def test_provider_adapters_parse_openai_compatible_and_anthropic_messages(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), MockProviderHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        old = os.environ.get("MOCK_PROVIDER_KEY")
        os.environ["MOCK_PROVIDER_KEY"] = "test-only-key"
        try:
            sys.path.insert(0, str(ROOT / "universal_runtime"))
            from providers import complete
            from unittest.mock import patch

            base_url = f"http://127.0.0.1:{server.server_address[1]}/v1"
            # A local HTTP mock exercises response parsing; transport security
            # is covered by a separate test and rejects credentials over HTTP.
            with patch("providers._validate_endpoint"):
                openai_result = complete({
                    "protocol": "openai_chat_completions", "base_url": base_url, "api_key_env": "MOCK_PROVIDER_KEY"
                }, "mock-openai", "system", [{"role": "user", "content": "hello"}])
                self.assertEqual(openai_result.text, "MOCK VERIFIED RESPONSE")

                anthropic_result = complete({
                    "protocol": "anthropic_messages", "base_url": base_url, "api_key_env": "MOCK_PROVIDER_KEY"
                }, "mock-anthropic", "system", [{"role": "user", "content": "hello"}])
                self.assertEqual(anthropic_result.text, "MOCK VERIFIED RESPONSE")

            local_result = complete({
                "protocol": "openai_chat_completions", "base_url": base_url, "auth": "none"
            }, "mock-local", "system", [{"role": "user", "content": "hello"}])
            self.assertEqual(local_result.text, "MOCK VERIFIED RESPONSE")
            self.assertIn("/v1/chat/completions", MockProviderHandler.paths)
            self.assertIn("/v1/messages", MockProviderHandler.paths)
        finally:
            if old is None:
                os.environ.pop("MOCK_PROVIDER_KEY", None)
            else:
                os.environ["MOCK_PROVIDER_KEY"] = old
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    def test_provider_transport_policy_and_config_secret_rejection(self):
        sys.path.insert(0, str(ROOT / "universal_runtime"))
        from providers import ProviderError, _validate_endpoint, _key_for

        _validate_endpoint("http://localhost:11434/v1", "none")
        _validate_endpoint("http://127.0.0.1:9000/v1", "none")
        with self.assertRaises(ProviderError):
            _validate_endpoint("http://api.example.com/v1", "none")
        with self.assertRaises(ProviderError):
            _validate_endpoint("http://localhost:9000/v1", "api_key")
        with self.assertRaises(ProviderError):
            _validate_endpoint("https://user" + ":" + "pass@example.com/v1", "api_key")
        with self.assertRaises(ProviderError):
            _validate_endpoint("http://169.254.169.254/latest", "none")
        with self.assertRaises(ProviderError):
            _key_for({"api_key": "do-not-store-inline-secrets"})

    def test_provider_rejects_unsafe_request_limits(self):
        sys.path.insert(0, str(ROOT / "universal_runtime"))
        from providers import ProviderError, complete
        provider = {"protocol": "openai_chat_completions", "base_url": "http://localhost:11434/v1", "auth": "none"}
        with self.assertRaises(ProviderError):
            complete(provider, "model", "system", [], timeout=0)
        with self.assertRaises(ProviderError):
            complete(provider, "model", "system", [], max_tokens=0)
        with self.assertRaises(ProviderError):
            complete(provider, "model", "system", [], temperature=float("nan"))

    def test_universal_runtime_completes_one_round_with_mock_provider(self):
        MockProviderHandler.calls = 0
        MockProviderHandler.paths = []
        server = ThreadingHTTPServer(("127.0.0.1", 0), MockProviderHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp) / "workspace"
            workspace.mkdir()
            install = subprocess.run([
                sys.executable, str(ROOT / "install.py"), "--platform", "codex",
                "--scope", "workspace", "--root", str(workspace),
            ], capture_output=True, text=True)
            self.assertEqual(install.returncode, 0, install.stdout + install.stderr)
            runtime_dir = workspace / ".polythink/universal_runtime"
            runtime_script = runtime_dir / "run_universal.py"
            config = runtime_dir / "models.json"
            config.write_text(json.dumps({
                "timeout_seconds": 20,
                "providers": {
                    "mock": {
                        "protocol": "openai_chat_completions",
                        "base_url": f"http://127.0.0.1:{server.server_address[1]}/v1",
                        "auth": "none",
                    }
                },
                "routing": {
                    "lead": {"provider": "mock", "model": "mock-model"},
                    "default_agent": {"provider": "mock", "model": "mock-model"},
                },
            }), encoding="utf-8")
            env = os.environ.copy()
            env["MOCK_PROVIDER_KEY"] = "test-only-key"
            try:
                proc = subprocess.run([
                    sys.executable, str(runtime_script),
                    "--problem", "Test cross-platform runtime", "--workspace", str(workspace),
                    "--config", str(config), "--rounds", "1", "--max-parallel", "10", "--evolution-review",
                ], capture_output=True, text=True, env=env, timeout=90)
                self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                sessions = list((workspace / ".polythink/sessions").iterdir())
                self.assertEqual(len(sessions), 1)
                session = sessions[0]
                self.assertTrue((session / "final-plan.md").is_file())
                self.assertTrue((session / "meta-evaluation.md").is_file())
                self.assertTrue((session / "evolution/proposal.md").is_file())
                self.assertEqual(len(list((session / "independent").glob("*.md"))), 10)
                self.assertEqual(len(list((session / "judges").glob("*.md"))), 3)
                report = json.loads((session / "run-report.json").read_text(encoding="utf-8"))
                self.assertEqual(report["independent_agents_completed"], 10)
                self.assertEqual(report["blind_judges_completed"], 3)
                self.assertEqual(report["rounds_completed"], 1)
                self.assertTrue(report["evolution_review_requested"])
                self.assertGreaterEqual(MockProviderHandler.calls, 95)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=2)

    def test_force_reinstall_preserves_user_provider_routing_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp) / "workspace"
            workspace.mkdir()
            first = subprocess.run([
                sys.executable, str(ROOT / "install.py"), "--platform", "codex",
                "--scope", "workspace", "--root", str(workspace),
            ], capture_output=True, text=True)
            self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
            config_path = workspace / ".polythink/universal_runtime/models.json"
            config_path.write_text('{"routing":{"lead":{"provider":"mock","model":"keep-me"}}}', encoding="utf-8")
            second = subprocess.run([
                sys.executable, str(ROOT / "install.py"), "--platform", "codex",
                "--scope", "workspace", "--root", str(workspace), "--force",
            ], capture_output=True, text=True)
            self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
            self.assertIn("keep-me", config_path.read_text(encoding="utf-8"))

    def test_global_gemini_cli_and_copilot_locations(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            home.mkdir()
            env = os.environ.copy()
            env["HOME"] = str(home)
            for platform, paths in {
                "gemini-cli": [".gemini/skills/polythink/SKILL.md", ".gemini/agents/pt-systems-architect.md"],
                "github-copilot": [".copilot/skills/polythink/SKILL.md", ".copilot/agents/pt-systems-architect.agent.md"],
            }.items():
                proc = subprocess.run([
                    sys.executable, str(ROOT / "install.py"), "--platform", platform, "--scope", "global"
                ], capture_output=True, text=True, env=env)
                self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                for relative in paths:
                    self.assertTrue((home / relative).is_file(), relative)
            self.assertTrue((home / ".polythink/agents/pt-systems-architect.md").is_file())

    def test_auto_detects_explicit_gemini_cli_and_copilot_configs(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp) / "workspace"
            (workspace / ".gemini" / "agents").mkdir(parents=True)
            (workspace / ".github" / "agents").mkdir(parents=True)
            proc = subprocess.run([
                sys.executable, str(ROOT / "install.py"), "--platform", "auto", "--scope", "workspace", "--root", str(workspace)
            ], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertTrue((workspace / ".gemini/skills/polythink/SKILL.md").is_file())
            self.assertTrue((workspace / ".github/skills/polythink/SKILL.md").is_file())

    def test_separate_installs_reuse_shared_agent_skill_and_profile_directories(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp) / "workspace"
            workspace.mkdir()
            for platform in ("codex", "antigravity", "cursor", "grok"):
                proc = subprocess.run([
                    sys.executable, str(ROOT / "install.py"), "--platform", platform,
                    "--scope", "workspace", "--root", str(workspace),
                ], capture_output=True, text=True)
                self.assertEqual(proc.returncode, 0, f"{platform}: {proc.stdout}{proc.stderr}")
            self.assertTrue((workspace / ".agents/skills/polythink/SKILL.md").is_file())
            self.assertEqual(len(list((workspace / ".cursor/agents").glob("pt-*.md"))), 25)
            self.assertTrue((workspace / ".grok/skills/polythink/SKILL.md").is_file())
            self.assertEqual(len(list((workspace / ".grok/agents").glob("pt-*.md"))), 25)


if __name__ == "__main__":
    unittest.main()
