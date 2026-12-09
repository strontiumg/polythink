# Changelog

## 14.0.0 — Universal Edition

- Rebranded Multi-Thinker as PolyThink.
- Added a shared platform-independent skill and canonical 25-agent role library.
- Added native adapters for Claude Code, Codex, Antigravity, Gemini CLI, GitHub Copilot, OpenCode, Cursor, and Grok Build.
- Added manual-chat workflows for standard chat interfaces.
- Added a provider-neutral API runtime for Anthropic Messages and OpenAI-compatible Chat Completions endpoints.
- Preserved the fixed Lead-versus-ten-specialists debate, blind judges, task meta-evaluation, and controlled Evolution Engine.

## Security hardening — 2026-12-10

- Added a dependency-free pre-publication security scanner for working-tree, staged-index, sensitive-filename, symlink, and reachable-Git-history checks.
- Hardened the universal provider runtime: HTTPS for remote endpoints, localhost-only unauthenticated HTTP, blocked redirects, bounded request/response sizes and timeouts, inline-secret rejection, and provider-error redaction.
- Constrained runtime artifact writes to the selected workspace and rejected symlinked state roots.
- Expanded `.gitignore` for provider configs, credentials, private keys, runtime data, and local artifacts.
- Added automated GitHub security preflight and CodeQL analysis workflows.
