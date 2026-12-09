# Gemini CLI adapter

Installer destinations:

- Skill: `.gemini/skills/polythink/` (workspace) or `~/.gemini/skills/polythink/` (global)
- Custom subagents: `.gemini/agents/pt-*.md` (workspace) or `~/.gemini/agents/pt-*.md` (global)

The installer generates Gemini CLI agent definitions with YAML frontmatter including `name`, `description`, and `kind: local`. Use `/polythink` to activate the skill. Run `/skills reload` or restart Gemini CLI after installation. Use `/agents` to inspect and manage custom subagents.

Agent Skills and local subagents are native Gemini CLI features. Their model choice, tool availability, turn limits, and permissions are governed by Gemini CLI configuration; the generated profiles do not independently grant permissions.

Official documentation: https://geminicli.com/docs/cli/skills/ and https://geminicli.com/docs/core/subagents/.
