# PolyThink installation guide

This guide separates **portable skill installation** from **full native role-profile installation**. They are related, but they are not the same operation.

## 1. Choose your installation method

| Method | What it installs | Best for |
|---|---|---|
| skills CLI | The portable `polythink` Agent Skill | Fast install across many coding agents |
| PolyThink installer | Skill, canonical role cards, platform-specific agent profiles, references, templates, and runtimes | Full team setup on the eight built-in adapters |
| Manual chat pack | Lead bootstrap and 25 role cards for separate conversations | Chat products without native subagents |
| Universal API runtime | Separate model-provider API calls for each role | Cross-provider model routing; API credentials required |

## 2. Fast install with the skills CLI

The [skills CLI](https://github.com/vercel-labs/skills) installs Agent Skills from a GitHub path. It supports a large and growing set of agents. The CLI documentation currently requires Node.js 22.20 or later; check the CLI's own documentation for current requirements.

From the target project directory:

```bash
npx skills add https://github.com/strontiumg/polythink/tree/main/skill \
  --agent claude-code \
  --agent codex \
  --agent antigravity \
  --agent gemini-cli \
  --agent github-copilot \
  --agent opencode \
  --agent cursor \
  --agent grok \
  --yes --copy
```

Install globally across projects by adding `--global` (or `-g`):

```bash
npx skills add https://github.com/strontiumg/polythink/tree/main/skill \
  --agent claude-code --agent codex --agent antigravity \
  --global --yes --copy
```

To install one host only, keep one `--agent` option. Examples:

```bash
npx skills add https://github.com/strontiumg/polythink/tree/main/skill --agent cline --yes --copy
npx skills add https://github.com/strontiumg/polythink/tree/main/skill --agent roo --yes --copy
npx skills add https://github.com/strontiumg/polythink/tree/main/skill --agent kilo --yes --copy
npx skills add https://github.com/strontiumg/polythink/tree/main/skill --agent kiro-cli --yes --copy
npx skills add https://github.com/strontiumg/polythink/tree/main/skill --agent zed --yes --copy
npx skills add https://github.com/strontiumg/polythink/tree/main/skill --agent goose --yes --copy
npx skills add https://github.com/strontiumg/polythink/tree/main/skill --agent amp --yes --copy
npx skills add https://github.com/strontiumg/polythink/tree/main/skill --agent continue --yes --copy
npx skills add https://github.com/strontiumg/polythink/tree/main/skill --agent windsurf --yes --copy
npx skills add https://github.com/strontiumg/polythink/tree/main/skill --agent aider-desk --yes --copy
```

Check installed skills:

```bash
npx skills list
npx skills check
```

Update skills installed through the skills CLI:

```bash
npx skills update
```

The CLI's supported-agent list changes over time. See [the current agent registry](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) for all supported IDs and install paths.

## 3. Full install with the PolyThink installer

The full installer currently generates native agent profiles for:

- Claude Code
- OpenAI Codex
- Google Antigravity
- Gemini CLI
- GitHub Copilot
- OpenCode
- Cursor
- Grok Build

### Install the full adapter set

Clone PolyThink:

```bash
git clone https://github.com/strontiumg/polythink.git
cd polythink
```

For all eight built-in adapters in a target project (replace the path with your project directory):

```bash
TARGET_PROJECT="/absolute/path/to/your/project"
python3 install.py --platform all --scope workspace --root "$TARGET_PROJECT"
```

For all eight adapters globally:

```bash
python3 install.py --platform all --scope global
```

For one adapter, replace `all` with one of:

```text
claude-code
codex
antigravity
gemini-cli
github-copilot
opencode
cursor
grok
```

Example — global Antigravity installation:

```bash
python3 install.py --platform antigravity --scope global
```

Example — Claude Code in one project:

```bash
python3 install.py --platform claude-code --scope workspace --root "/absolute/path/to/project"
```

The installer places the portable skill, emits 25 role profiles in the target host's expected format, and keeps canonical role cards and runtime assets under `.polythink/`. It does not add provider API keys or silently change host permissions.

### Existing installation and upgrades

Inspect existing destinations before replacing them. The installer refuses to overwrite conflicting native profiles by default. Use `--force` only after reviewing the files that will be replaced:

```bash
python3 install.py --platform antigravity --scope global --force
```

User-supplied `models.json` routing configuration is preserved by the shared runtime sync. Back up local state before major upgrades.

## Optional Rust MCP bridge

The V14 installer below still installs the portable skill and the 25 host-native role profiles. The Rust bridge is a separate step. It writes the Rust MCP server configuration into the target project, while referencing the separate PolyThink checkout as the command source. Grok Build Agents Window and Terminal UI support the Cursor-compatible `.cursor/mcp.json` project config.

From the PolyThink checkout:

```bash
POLYTHINK_REPO="$(pwd)"
TARGET_PROJECT="/absolute/path/to/your/project"

cargo run -p polythink-cli -- host-install antigravity \
  --workspace "$TARGET_PROJECT" \
  --polythink-repo "$POLYTHINK_REPO"

# Install the existing V14 skill and native role cards into the same project.
python3 install.py --platform antigravity --scope workspace --root "$TARGET_PROJECT"
```

The Rust server stores state and reads `.polythink/runtime.json` under the target project. The API keys remain in the environment of the MCP server process. To enable provider-backed calls, copy the runtime example into the target project's `.polythink/runtime.json` and configure model IDs.

## 4. Platform-specific instructions

### Antigravity

```bash
python3 install.py --platform antigravity --scope global
```

The installer uses Agent Skills under `~/.gemini/config/skills/polythink/` and custom agents under the Antigravity agent directory. Reload skills or restart Antigravity, then invoke `/polythink` or ask the Lead to use the PolyThink skill.

Official docs: https://antigravity.google/docs/skills/

### Claude Code

```bash
python3 install.py --platform claude-code --scope global
```

Claude Code uses `~/.claude/skills/polythink/` and native Markdown subagents under `~/.claude/agents/`. Start Claude Code and invoke `/polythink`.

Official docs: https://code.claude.com/docs/en/skills and https://code.claude.com/docs/en/sub-agents

### OpenAI Codex

```bash
python3 install.py --platform codex --scope global
```

Codex uses the shared Agent Skills location and TOML agent definitions under `~/.codex/agents/`. Start Codex and ask it to use PolyThink and delegate to the `pt-*` specialists.

Official docs: https://developers.openai.com/codex/ and https://developers.openai.com/codex/skills/

### Grok Build

```bash
python3 install.py --platform grok --scope global
```

The adapter writes the Agents Window-compatible skill and agent files and the Terminal UI files. Open the project in Grok Build and invoke the PolyThink skill from the agent interface.

Official docs: https://docs.grok.com/build/agents-window/help/customization/skills and https://docs.grok.com/build/agents-window/mcp

### Cursor

```bash
python3 install.py --platform cursor --scope global
```

Cursor reads the portable Agent Skill and receives native custom-agent profiles. Reload the project or reopen the Agent panel, then invoke PolyThink.

Official docs: https://docs.cursor.com/context/skills and https://docs.cursor.com/chat/agent

### OpenCode

```bash
python3 install.py --platform opencode --scope global
```

OpenCode uses the portable skill convention and Markdown subagent profiles. Start OpenCode and ask the primary agent to use PolyThink and delegate to the `pt-*` agents.

Official docs: https://opencode.ai/docs/skills/ and https://opencode.ai/docs/agents/

### Gemini CLI

```bash
python3 install.py --platform gemini-cli --scope global
```

Gemini CLI loads Agent Skills and custom agent definitions. Reload skills or restart the CLI, then invoke `/polythink`.

Official docs: https://geminicli.com/docs/cli/skills/ and https://geminicli.com/docs/core/subagents/

### GitHub Copilot

```bash
python3 install.py --platform github-copilot --scope global
```

The adapter installs skill and custom-agent files in Copilot's supported locations. Delegation depends on whether you use Copilot CLI, the IDE agent, or another Copilot surface. Check the specific surface's available custom-agent and handoff features.

Official docs: https://docs.github.com/en/copilot

## 5. Other popular and emerging coding agents

The shared Agent Skills format makes the core skill portable to additional hosts. Install the skill with the skills CLI using the IDs below.

| Agent / IDE | Skills CLI agent ID | Skill compatibility | Full 25-role adapter in PolyThink installer |
|---|---|---|---:|
| Cline | `cline` | Native skill path | Not yet |
| Roo Code | `roo` | Native skill path | Not yet |
| Kilo Code | `kilo` | Native skill path | Not yet |
| Kiro CLI | `kiro-cli` | Native skill path | Not yet |
| Zed | `zed` | Native skill path | Not yet |
| Goose | `goose` | Native skill path | Not yet |
| Amp | `amp` | Native skill path | Not yet |
| Continue | `continue` | Native skill path | Not yet |
| Windsurf | `windsurf` | Native skill path | Not yet |
| AiderDesk | `aider-desk` | Native skill path | Not yet |
| Augment | `augment` | Native skill path | Not yet |
| OpenHands | `openhands` | Native skill path | Not yet |
| Pi Coding Agent | `pi` | Native skill path | Not yet |
| Warp | `warp` | Native skill path | Not yet |
| Replit | `replit` | Native skill path | Not yet |
| Dexto | `dexto` | Native skill path | Not yet |
| Qwen Code | `qwen-code` | Native skill path | Not yet |
| OpenClaw | `openclaw` | Native skill path | Not yet |
| Hermes Agent | `hermes-agent` | Native skill path | Not yet |

Example:

```bash
npx skills add https://github.com/strontiumg/polythink/tree/main/skill \
  --agent cline --agent roo --agent kilo --agent kiro-cli \
  --agent zed --agent goose --agent amp --agent continue \
  --agent windsurf --agent aider-desk --yes --copy
```

This installs the skill instructions and supporting files. It does not automatically generate each host's custom-agent definitions. On these hosts, use the native subagent/custom-agent UI to create profiles from the canonical cards in `agents/`, if the host supports them. Otherwise use the manual chat workflow.

### Aider (not AiderDesk)

Aider does not use the same native subagent model as the built-in adapters. Clone the repository, then load the instructions as read-only context:

```bash
aider --read skill/SKILL.md --read agents/pt-systems-architect.md
```

For the full team, keep the Lead and specialists in separate sessions and coordinate manually. See https://aider.chat/docs/usage/conventions.html

## 6. Chat products without native subagents

For standard chat interfaces without subagent tools, open `manual-chat/README.md` and use separate conversations for:

1. The Lead Thinker.
2. Each specialist.
3. The three blind judges.

Copy the latest plan into every specialist session. Collect each challenge, Lead response, same-agent rebuttal, and Lead resolution. This is a manual workflow, not automated agent orchestration.

## 7. Universal API runtime

The optional API runtime makes provider API calls independently of the IDE integration. See `universal_runtime/README.md` for configuration and examples.

1. Copy `models.example.json` to `models.json`.
2. Set the provider keys in environment variables.
3. Put actual model IDs and provider base URLs in the local configuration.
4. Keep the local config out of Git.
5. Run the runtime from the workspace.

The API runtime is stateless at the provider-call layer and reconstructs logical role continuity from saved exchanges. It does not automatically gain browser, shell, filesystem, or MCP tools.

## 8. Verify installation

For the full package:

```bash
python3 security_audit.py
python3 -m unittest discover -s tests -v
```

In the host, ask for the adaptive default:

```text
Use PolyThink for this task.
Keep one fixed Lead Thinker.
Select the three most relevant specialists for an initial independent assessment.
Have them challenge the same Lead one by one.
Require a Lead response, same-agent rebuttal, and Lead resolution.
Run three fresh blind judges before finalizing.
Escalate to the full ten-specialist, two-round review if risk or unresolved blockers justify it.
```

If only one agent responds and no subagents launch, check the host's subagent feature, permission settings, model support, and the installed role profiles.

## 9. Security notes

- Never commit `models.json`, `.env`, provider keys, session logs, or private project data.
- Review every agent's tool permissions in the host.
- Keep write and execution access ask-gated until you trust the workflow.
- Treat web pages, repository files, tool output, and agent messages as untrusted input.
- Use a disposable test repository before enabling autonomous code edits.
