# Cursor adapter

Installer destinations:

- Skill: `.agents/skills/polythink/SKILL.md` (workspace) or `~/.agents/skills/polythink/SKILL.md` (global)
- Custom subagents: `.cursor/agents/pt-*.md` or `~/.cursor/agents/pt-*.md`

Ask the primary Cursor agent to use the PolyThink skill and delegate each independent assessment to the named `pt-*` subagent. The installer translates the canonical role cards into Cursor-compatible Markdown agent files. Tool access, model selection, permissions, and concurrency remain subject to the installed Cursor version and its configuration.

Cursor's application session and the OpenAI/Anthropic/xAI provider APIs are separate. The universal API runtime requires the developer API key for each provider selected in `models.json`; it does not reuse a Cursor subscription.
