# PolyThink V14 platform adapters

The canonical agent role cards live in `../agents/`; the canonical skill protocol lives in `../skill/`. The installer translates the same source instructions into each host's supported native format.

- `claude-code/`: Claude Code skill and Markdown subagent notes.
- `codex/`: Codex skill, TOML agent profiles, and optional concurrency snippet.
- `antigravity/`: Antigravity skill and native Markdown custom-agent notes.
- `gemini-cli/`: Gemini CLI Agent Skill and local Markdown custom subagents.
- `github-copilot/`: Copilot Agent Skill and Markdown custom-agent profiles for repository or user scope.
- `opencode/`: OpenCode skill and Markdown subagent notes.
- `cursor/`: Cursor skill and Markdown custom-agent notes.
- `grok/`: Grok Build integration notes, standard Grok chat workflow, and xAI API notes.
- `generic/`: open Agent Skills-compatible host guidance.

Provider-specific API routing is documented in `../universal_runtime/README.md`. API credentials are separate from application subscriptions. Platform paths and delegation capabilities can change; verify host-specific behavior before changing a production workspace.
