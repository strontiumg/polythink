# Platform compatibility

PolyThink has one platform-independent skill and 25 canonical role cards. The integration layer translates those cards into host-specific files where a native adapter exists.

## Compatibility levels

| Level | Meaning |
|---|---|
| **Full adapter** | The PolyThink installer writes the portable skill and host-native role-profile files. |
| **Skill compatible** | The host can load the portable Agent Skill, but PolyThink does not generate all of its custom-agent profiles. |
| **Manual** | Load the Lead instructions and role cards into separate conversations yourself. |

A portable skill does not guarantee that a host can launch ten subagents, run them concurrently, or preserve their sessions. Those capabilities belong to the host.

## Full adapters in the current release

| Host | Install target | Skill location (workspace) | Agent profile location (workspace) |
|---|---|---|---|
| Claude Code | `claude-code` | `.claude/skills/polythink/` | `.claude/agents/` |
| OpenAI Codex | `codex` | `.agents/skills/polythink/` | `.codex/agents/` |
| Google Antigravity | `antigravity` | `.agents/skills/polythink/` | `.agents/agents/` |
| Gemini CLI | `gemini-cli` | `.gemini/skills/polythink/` | `.gemini/agents/` |
| GitHub Copilot | `github-copilot` | `.github/skills/polythink/` | `.github/agents/` |
| OpenCode | `opencode` | `.opencode/skills/polythink/` | `.opencode/agents/` |
| Cursor | `cursor` | `.agents/skills/polythink/` | `.cursor/agents/` |
| Grok Build | `grok` | Agent Skills / Grok Build skill locations | Cursor-compatible and Grok Terminal agent locations |

Install one host:

```bash
python3 install.py --platform antigravity --scope workspace --root "$PWD"
```

Install all eight built-in adapters:

```bash
python3 install.py --platform all --scope workspace --root "$PWD"
```

The installer writes 25 role profiles per supported adapter. It also keeps canonical role cards and shared runtime files under `.polythink/`.

## Additional compatible hosts

The open Agent Skills ecosystem maintains a separate registry of supported hosts. The list changes as agents add support, so use the registry as the source of truth.

| Host | Skills CLI ID | Typical skill installation path (workspace) | Notes |
|---|---|---|---|
| Cline | `cline` | `.cline/skills/` or CLI-selected path | Skills supported; configure agents separately |
| Roo Code | `roo` | `.roo/skills/` or `.agents/skills/` | Supports mode-specific skills and custom modes |
| Kilo Code | `kilo` | `.agents/skills/` | Supports custom agents, subagents, permissions, and skills |
| Kiro CLI | `kiro-cli` | `.kiro/skills/` | Skills and custom agents; custom agents may need explicit skill resources |
| Zed | `zed` | `.agents/skills/` | Skills apply to Zed Agent; external agents use their own configuration |
| Goose | `goose` | `.goose/skills/` or shared Agent Skills path | Supports reusable skills |
| Amp | `amp` | `.agents/skills/` | Supports project and personal skills |
| Continue | `continue` | `.continue/skills/` | Agent configuration is defined separately in Continue config |
| Windsurf | `windsurf` | `.windsurf/skills/` | Use Cascade's skill support; verify the current Windsurf/Devin product surface |
| AiderDesk | `aider-desk` | `.aider-desk/skills/` | Skills CLI integration |
| Augment | `augment` | `.augment/skills/` | Skills CLI integration |
| OpenHands | `openhands` | `.openhands/skills/` | Skills CLI integration |
| Pi | `pi` | Agent-specific path | Skills CLI integration |
| Warp | `warp` | Agent-specific path | Skills CLI integration |
| Replit | `replit` | `.agents/skills/` | Skills CLI integration |
| Dexto | `dexto` | `.agents/skills/` | Skills CLI integration |
| Qwen Code | `qwen-code` | `.qwen/skills/` | Skills CLI integration |
| OpenClaw | `openclaw` | `skills/` | Skills CLI integration |
| Hermes Agent | `hermes-agent` | `.hermes/skills/` | Skills CLI integration |

Install one or more of these hosts using:

```bash
npx skills add https://github.com/strontiumg/polythink/tree/main/skill \
  --agent cline --agent roo --agent kilo --agent kiro-cli \
  --agent zed --agent goose --agent amp --agent continue \
  --agent windsurf --agent aider-desk --agent augment \
  --agent openhands --agent pi --agent warp --yes --copy
```

The skills CLI agent IDs and installation paths are maintained outside PolyThink. Check the [current supported-agent documentation](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) before scripting a fleet install.

## Native subagent behavior

Where available, configure the canonical role cards in `agents/` as the host's custom agents/subagents. The task team consists of:

- One fixed Lead Thinker.
- Ten task specialists.
- Three fresh blind judges.
- One task Meta-Evaluator.

The optional evolution team consists of:

- One Evolution Lead.
- Ten Evolution Council specialists.

Hosts that support only skills but not custom agents can still load PolyThink's procedure. They may need a manual multi-session workflow and cannot be assumed to execute all 25 roles automatically.

## Provider API runtime

The universal API runtime can be used separately from the native host. It supports Anthropic Messages and OpenAI-compatible Chat Completions protocols. It requires API credentials, makes stateless provider requests, and does not automatically inherit the IDE's tools, login, or subscription.

## Official platform references

- [Claude Code skills](https://code.claude.com/docs/en/skills) and [subagents](https://code.claude.com/docs/en/sub-agents)
- [Codex](https://developers.openai.com/codex/) and [Agent Skills](https://developers.openai.com/codex/skills/)
- [Antigravity skills](https://antigravity.google/docs/skills/)
- [Gemini CLI skills](https://geminicli.com/docs/cli/skills/) and [subagents](https://geminicli.com/docs/core/subagents/)
- [GitHub Copilot](https://docs.github.com/en/copilot)
- [OpenCode skills](https://opencode.ai/docs/skills/) and [agents](https://opencode.ai/docs/agents/)
- [Grok Build skills](https://docs.grok.com/build/agents-window/help/customization/skills)
- [Cline skills](https://docs.cline.bot/customization/skills)
- [Roo Code skills](https://roocodeinc.github.io/Roo-Code/features/skills/)
- [Kilo Code customization](https://kilo.ai/docs/customize)
- [Kiro skills](https://kiro.dev/docs/skills/)
- [Zed skills](https://zed.dev/docs/ai/skills)
- [Goose skills](https://goose-docs.ai/docs/guides/context-engineering/using-skills/)
- [Amp skills](https://ampcode.com/docs/customize/skills)
- [Continue configuration](https://docs.continue.dev/reference)
- [Agent Skills CLI](https://github.com/vercel-labs/skills)
