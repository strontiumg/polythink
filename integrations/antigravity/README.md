# Google Antigravity adapter

Installer destinations:

- Skill: `.agents/skills/polythink/SKILL.md` (workspace) or `~/.gemini/config/skills/polythink/SKILL.md` (global)
- Custom agents: `.agents/agents/pt-*.md` or `~/.gemini/config/agents/pt-*.md`

Invoke `/polythink`. Antigravity discovers the skill and Markdown custom subagents from these locations. The V14 Antigravity SDK runner is retained as a legacy native integration and is installed under `.polythink/sdk_runtime/`; V14 also offers the provider-neutral API runtime under `.polythink/universal_runtime/`.

Current locations are documented in Antigravity's customization discovery guide: https://antigravity.google/docs/customization-discovery/.
