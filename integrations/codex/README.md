# Codex adapter

Installer destinations:

- Skill: `.agents/skills/polythink/SKILL.md` (workspace) or `~/.agents/skills/polythink/SKILL.md` (global)
- Custom agents: `.codex/agents/pt-*.toml` or `~/.codex/agents/pt-*.toml`

Ask Codex to use the `polythink` skill and explicitly delegate the ten independent assessments to the named `pt-*` agents. Codex custom agents use TOML with `name`, `description`, and `developer_instructions`; the installer generates these from the shared Markdown role cards.

Codex subagents inherit the parent session's sandbox and approval policy. The agent TOML prompts do not create independent security boundaries. Set parent-session permissions before running. If you want all ten specialist agents active concurrently, merge the optional snippet in `codex-concurrency.toml` into your `.codex/config.toml`; otherwise Codex may run fewer agents concurrently and queue the rest.

The main Lead should retain the debate order and re-contact each specialist for rebuttals. If Codex starts a new thread rather than resuming the specialist context, provide the saved exchange and label continuity as reconstructed.

Codex app/CLI usage and OpenAI API credentials are separate. The universal API runtime needs an `OPENAI_API_KEY` when using the OpenAI API; it does not use your Codex sign-in session.
