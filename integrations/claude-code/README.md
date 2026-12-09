# Claude Code adapter

Installer destinations:

- Skill: `.claude/skills/polythink/SKILL.md` (workspace) or `~/.claude/skills/polythink/SKILL.md` (global)
- Subagents: `.claude/agents/pt-*.md` or `~/.claude/agents/pt-*.md`

Invoke `/polythink` or ask Claude Code to use the PolyThink skill. Instruct the main Claude session to use the Agent tool for each specialist. Use the same named specialist again for its rebuttal when the runtime/session supports resumption; otherwise pass the saved exchange back to a newly invoked subagent and disclose reconstructed continuity.

The adapter does not enable tools that are unavailable in your Claude Code session. Subagents inherit/receive only the host's configured capabilities. Tool access, approvals and sandbox controls remain governed by Claude Code settings.

Claude Code plan/billing and the Anthropic API are separate execution paths. The native skill uses the active Claude Code session. The cross-provider API runtime requires an `ANTHROPIC_API_KEY` if Claude API is selected; a Claude Code subscription does not populate that key.
