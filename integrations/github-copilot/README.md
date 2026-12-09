# GitHub Copilot adapter

Installer destinations:

- Workspace skill: `.github/skills/polythink/SKILL.md`
- Workspace custom agents: `.github/agents/pt-*.agent.md`
- Global skill: `~/.copilot/skills/polythink/SKILL.md`
- Global custom agents: `~/.copilot/agents/pt-*.agent.md`

GitHub Copilot supports Agent Skills and custom agents across Copilot CLI, the Copilot app, cloud agent, and supported IDEs. The exact delegation controls and supported profile properties vary by surface and version. In Copilot CLI, use `/agent` to view available custom agents. Ask the primary agent to follow the PolyThink skill and delegate to the named specialist profiles.

The generated profiles include `name` and `description` frontmatter plus the canonical role instructions. They do not pre-approve shell execution or change Copilot permission settings. Tool permissions remain under Copilot's settings and approval model.

Official documentation:
- Skills: https://docs.github.com/en/copilot/concepts/customizations/agent-skills
- Custom agents: https://docs.github.com/en/copilot/concepts/customizations/custom-agents
- CLI agent locations: https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference
