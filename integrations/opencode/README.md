# OpenCode adapter

Installer destinations:

- Skill: `.opencode/skills/polythink/SKILL.md` (workspace) or `~/.config/opencode/skills/polythink/SKILL.md` (global)
- Subagents: `.opencode/agents/pt-*.md` or `~/.config/opencode/agents/pt-*.md`

Ask the primary agent to use the PolyThink skill and invoke each named `pt-*` subagent. The installer translates the shared role cards into OpenCode's Markdown agent format with `mode: subagent`. Permissions and model assignments remain configurable in OpenCode.
