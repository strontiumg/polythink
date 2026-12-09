# PolyThink V14 — Universal Cross-Platform Edition

PolyThink V14 is a portable multi-agent reasoning, debate, verification, and controlled self-improvement system. One fixed Lead Thinker owns one evolving plan and debates ten specialists individually. Three fresh blind judges audit the candidate. A task Meta-Evaluator reviews process quality. A separate Evolution Engine can convene its own Lead and ten specialists to propose system improvements, then benchmark candidates before any human-approved promotion.

The **protocol, agent role cards, memory model, evaluation rules, and evolution process are platform-independent**. Platform adapters translate the same 25 canonical role cards into the host's native format. The optional universal API runtime routes roles across different model-provider APIs.

V14 adds native installation targets for **Gemini CLI** and **GitHub Copilot** alongside Claude Code, Codex, Antigravity, OpenCode, Cursor, and Grok Build. It also includes manual-chat instructions for ordinary chat products and an API runtime for compatible model endpoints.

V14 improves prompts, procedures, memory, orchestration, routing, and eligible runtime components. It does **not** retrain model weights and is not AGI. It never silently deploys its own changes.

**PolyThink — Many perspectives. One stronger decision.** The rebrand is applied consistently to the skill slug (`polythink`), agent IDs (`pt-*`), shared state directory (`.polythink/`), runtime entry points, documentation, and installer output. See [BRAND.md](BRAND.md) and [BRAND-ASSETS.md](BRAND-ASSETS.md).

## Supported platforms and modes

| Platform | Native skill | Native specialist profiles | Notes |
|---|---|---|---|
| Claude Code | Yes | Markdown subagents in `.claude/agents/` | Uses the active Claude Code session and its permissions. |
| OpenAI Codex | Yes | TOML agents in `.codex/agents/` | Uses Codex subagent delegation and parent-session permissions. |
| Google Antigravity | Yes | Markdown agents in `.agents/agents/` | Uses Antigravity custom subagents and Agent Skills. |
| Gemini CLI | Yes | Markdown subagents in `.gemini/agents/` | Uses Gemini CLI Agent Skills and local custom subagents. |
| GitHub Copilot | Yes | Markdown custom agents in `.github/agents/` | Supported Copilot CLI, Copilot app/cloud surfaces, and IDEs; delegation details vary by surface. |
| OpenCode | Yes | Markdown subagents in `.opencode/agents/` | Uses OpenCode's skill and agent configuration. |
| Cursor | Yes | Markdown subagents in `.cursor/agents/` | Uses Cursor's custom subagent support. |
| Grok Build | Yes | `.cursor/agents/` for Agents Window and `.grok/agents/` for Terminal UI | Grok Build supports skills and custom agents; ordinary Grok chat is a separate use case. |
| Generic Agent Skills host | Yes, when it supports the Agent Skills folder convention | Portable role cards; map to host-native agents if available | If no subagents exist, use manual separate sessions or the API runtime. |
| Standard Claude chat, ChatGPT, Gemini chat, standard Grok chat | Manual chat pack | Separate chats, manually coordinated | No automated subagent execution unless the chat product exposes a compatible agent feature. |

**Important distinction:** A shared `SKILL.md` is portable across many Agent Skills-compatible products. Native agent profiles and delegation controls are platform-specific. The installer does not create capabilities that a host does not expose. For example, a plain chat page may read the role prompts but cannot automatically launch ten independent sessions.

## Architecture

### Task-solving team

- 1 fixed Lead Thinker.
- 10 independent task specialists.
- 3 fresh blind judges.
- 1 task Meta-Evaluator.

### System-evolution team

- 1 Evolution Lead.
- 10 Evolution Council specialists: Reasoning Optimizer, Memory Engineer, Prompt Architect, Benchmark Specialist, Model Researcher, Architecture Optimizer, Performance Analyst, Adversarial Reviewer, Reliability Engineer, and Independent Evaluator.

**Total custom agent profiles: 25.** The Evolution Council is optional because it adds model calls, latency, and cost. The API runtime's `--evolution-review` stage generates a proposal and debate record; benchmark execution and promotion remain separate steps.

## What's included

- `skill/` — canonical cross-platform Agent Skill, references, scripts, benchmark suite, and templates.
- `agents/` — 25 canonical source role cards shared across adapters.
- `integrations/` — platform-specific installation and usage notes.
- `grok/` and `manual-chat/` — manual multi-chat prompts for standard chat products.
- `universal_runtime/` — provider-neutral API orchestrator and example model-routing configuration.
- `sdk_runtime/` — legacy Antigravity SDK workflow runner.
- `install.py` — installer for all supported local adapters.
- `migrate_legacy.py` — non-destructive migration from the previous product name and storage paths.
- `BRAND.md` / `BRAND-ASSETS.md` — canonical product and visual identity.
- `tests/` — offline tests for workflow, adapters, provider protocols, and installation behavior.

## Install

Extract the ZIP and open a terminal in the extracted `polythink-v14-universal` folder.

### Install for one platform

```bash
python3 install.py --platform claude-code --scope workspace --root "$PWD"
python3 install.py --platform codex --scope workspace --root "$PWD"
python3 install.py --platform antigravity --scope workspace --root "$PWD"
python3 install.py --platform gemini-cli --scope workspace --root "$PWD"
python3 install.py --platform github-copilot --scope workspace --root "$PWD"
python3 install.py --platform opencode --scope workspace --root "$PWD"
python3 install.py --platform cursor --scope workspace --root "$PWD"
python3 install.py --platform grok --scope workspace --root "$PWD"
```

Run only the command for the platform(s) you use.

### Install adapters for all supported platforms

```bash
python3 install.py --platform all --scope workspace --root "$PWD"
```

This installs each native adapter. Claude Code, Codex, Antigravity, Cursor, and Grok Build can share an Agent Skills directory when the host supports that convention; the installer avoids duplicate writes. Gemini CLI and GitHub Copilot receive their own documented native skill and agent directories. Cursor and Grok Build Agents Window share `.cursor/agents`; the installer avoids writing the same files twice there. Grok Build also receives its Terminal UI skill and profiles under `.grok/skills/` and `.grok/agents/`.

### Global installation

```bash
python3 install.py --platform all --scope global
```

Global installation writes into your home configuration directories. GitHub Copilot uses `~/.copilot/skills/` and `~/.copilot/agents/`; Gemini CLI uses `~/.gemini/skills/` and `~/.gemini/agents/`. Use global scope only when you want PolyThink available across projects.

### Auto-detect a workspace

```bash
python3 install.py --platform auto --scope workspace --root "$PWD"
```

Auto-detection only selects adapters based on recognizable configuration folders. When in doubt, pass an explicit `--platform` value.

### Upgrade from the previous Multi-Thinker name

V14 uses the new `polythink` skill slug, `pt-*` agent IDs, and `.polythink/` state directory. To preserve sessions, memory, routing files, and other shared state from a previous installation, run the migration helper before or after installing PolyThink:

```bash
python3 migrate_legacy.py --scope workspace --root "$PWD" --dry-run
python3 migrate_legacy.py --scope workspace --root "$PWD"
```

For a global installation, use `--scope global`. The migration copies `.multi-thinker/` into `.polythink/`, preserves filename conflicts separately, and leaves the original directory untouched. After PolyThink is installed and verified, old native skill folders and canonical `mt-*` agent files can be archived reversibly:

```bash
python3 migrate_legacy.py --scope workspace --root "$PWD" --archive-legacy-adapters
```

This archives old adapter files rather than deleting them. Review the printed paths before using the archive option.

### Existing installation

Inspect your current configuration before replacing it. Use `--force` only when you want the named PolyThink destinations replaced:

```bash
python3 install.py --platform codex --scope workspace --root "$PWD" --force
```

The installer does not edit provider API keys or silently change host permission settings.

## Usage by platform

After installation, reload the platform's skills/agents if required, then ask the primary agent to use `polythink` or invoke `/polythink` where supported.

- **Claude Code:** invoke `/polythink`, or ask Claude Code to use the skill and delegate to the `pt-*` subagents with its Agent tool.
- **Codex:** ask Codex to use the skill and delegate independent assessments to the named `pt-*` custom agents.
- **Antigravity:** invoke `/polythink`; custom agents are installed under `.agents/agents/`.
- **Gemini CLI:** use `/polythink` after `/skills reload` or restarting the CLI; agents are installed under `.gemini/agents/` and can be managed with `/agents`.
- **GitHub Copilot:** use the skill from `.github/skills/`; custom agents are in `.github/agents/`. In Copilot CLI, invoke `/agent` to inspect available roles. The IDE, app, and cloud surfaces have different delegation and tool behavior, so verify the available controls in the specific host.
- **OpenCode:** ask the primary agent to use the skill and launch the named `pt-*` subagents.
- **Cursor:** invoke `/polythink` or ask the primary agent to follow the skill and use the custom `pt-*` subagents.
- **Grok Build:** Agents Window uses `.agents/skills/` and `.cursor/agents/`; Terminal UI has its own `.grok/skills/` and `.grok/agents/` installation.
- **Standard Claude chat, ChatGPT, Gemini chat, or standard Grok chat:** use `.polythink/manual-chat/README.md` and `.polythink/agents/`. Keep a separate conversation for the Lead, each specialist, and each blind judge; this requires manual copying. It is not automated agent execution.
- **Other compatible hosts:** install the generic Agent Skills package, then map the 25 role cards to the host's agent format. The universal API runtime is another option if its model provider implements one of the supported API protocols.

## Universal multi-provider API runtime

The universal runtime is optional. It calls model-provider APIs directly, independently of native Claude Code, Codex, Antigravity, Gemini CLI, Copilot, Cursor, OpenCode, or Grok Build application sessions.

Supported protocols in this release:

- Anthropic Messages API for Claude models.
- OpenAI-compatible Chat Completions APIs, with examples for OpenAI, xAI/Grok, OpenRouter, Gemini, Mistral, and local Ollama.
- Other OpenAI-compatible API providers can be added by setting their documented base URL, API-key environment variable, and actual model IDs in `models.json`.

### Configure

Copy the example configuration:

```bash
cp .polythink/universal_runtime/models.example.json \
   .polythink/universal_runtime/models.json
```

Set environment variables for the providers you select:

```bash
export ANTHROPIC_API_KEY="..."
export OPENAI_API_KEY="..."
export XAI_API_KEY="..."
export OPENROUTER_API_KEY="..."
export GEMINI_API_KEY="..."
export MISTRAL_API_KEY="..."
```

Edit `models.json` with real model IDs and route the Lead, default specialists, judges, and Evolution Council roles to the desired providers. Do not put API keys in the JSON file or commit them to source control. Different role IDs can use different providers and model IDs; you do not need to use one provider for every agent.

### Run

```bash
python3 .polythink/universal_runtime/run_universal.py \
  --problem "Design a reliable AI research system" \
  --workspace "$PWD" \
  --config .polythink/universal_runtime/models.json \
  --rounds 2 \
  --evolution-review
```

Omit `--evolution-review` for the normal task team without the additional Evolution Council.

**Billing:** API usage is billed by each selected provider. A Claude, ChatGPT, Grok, Gemini, Copilot, Codex, or other application subscription does not automatically supply developer API credentials or API credits. Use the provider's developer account and API key for this mode.

**Continuity and tools:** The API runner makes separate stateless requests and reconstructs logical agent continuity from saved exchanges. It does not create provider-native persistent agent sessions. This release performs text reasoning only; it does not automatically call browser search, shell, filesystem, MCP, or code-execution tools through the API. Tool-backed claims must be supplied by a native host or a separately configured tool adapter.

## Debate and self-improvement flow

```text
USER TASK
   |
   v
FIXED LEAD -> PLAN V0
   |
   v
10 INDEPENDENT SPECIALISTS
   |
   v
ALTERNATIVE PLAN COMPARISON
   |
   v
ROUND 1: AGENT CHALLENGE -> LEAD RESPONSE -> SAME AGENT REBUTTAL -> LEAD RESOLUTION
   |
   v
ROUND 2: SAME 10 AGENTS, SAME BILATERAL EXCHANGE, LATEST PLAN
   |
   v
3 FRESH BLIND JUDGES -> LEAD FINAL SYNTHESIS
   |
   v
META-EVALUATOR
   |
   v
OPTIONAL EVOLUTION COUNCIL
   |
   v
CANDIDATE -> BENCHMARK + REGRESSION -> HUMAN APPROVAL -> PROMOTE OR REJECT
```

The Lead owns the final plan. The majority does not decide. A single well-supported objection can overturn an unsupported assumption. Disagreement and uncertainty remain visible when unresolved.

## Self-improvement and safety gates

The Evolution Engine stores lessons, performance observations, and candidate changes separately from production instructions. It can propose and test candidate improvements against a fixed benchmark and holdout set. Promotion requires a passing evaluation and explicit human approval. The promotion helper enforces an allowlist and rollback path. No agent can approve its own changes, edit protected system policy, or silently rewrite active production instructions.

## Tests and validation

Run the package's offline tests from its root:

```bash
python3 -m unittest discover -s tests -v
python3 -m py_compile install.py universal_runtime/providers.py universal_runtime/run_universal.py
```

Offline tests validate local code, adapter file generation, and mocked API/workflow behavior. They do not prove live sign-in, actual platform agent dispatch, provider availability, or production model quality. Before high-stakes use, test each platform adapter in a disposable workspace with your normal permissions and a non-critical task.

## Official platform documentation

- Claude Code: https://docs.anthropic.com/en/docs/claude-code/sub-agents and https://docs.anthropic.com/en/docs/claude-code/skills
- OpenAI Codex: https://developers.openai.com/codex/subagents and https://developers.openai.com/codex/skills
- Antigravity: https://antigravity.google/docs/skills/ and https://antigravity.google/docs/custom-subagents/
- Gemini CLI: https://geminicli.com/docs/cli/skills/ and https://geminicli.com/docs/core/subagents/
- GitHub Copilot: https://docs.github.com/en/copilot/concepts/customizations/agent-skills and https://docs.github.com/en/copilot/concepts/customizations/custom-agents
- OpenCode: https://opencode.ai/docs/skills and https://opencode.ai/docs/agents
- Grok Build: https://docs.grok.com/build/agents-window/help/customization/skills and https://docs.grok.com/build/agents-window/learn/customizing-agents

## Known limitations

- Native subagent orchestration depends on each host's current feature set, model access, configuration, permissions, and concurrency limits.
- The API runtime is text-only and stateless per request in this release; provider-native agent sessions and external tools are not automatically available.
- Standard chat products without agent dispatch use the manual separate-session pack.
- The legacy Antigravity SDK runner is platform-specific and may need changes as its workflow API evolves.
- PolyThink improves orchestration and methods; it does not train model weights, guarantee correctness, or constitute AGI.

## Security and privacy

Run the dependency-free preflight before staging or publishing changes:

```bash
python3 security_audit.py --git-history
```

The scanner checks the working tree, staged Git index, reachable Git history, sensitive filenames, symlinks, and common provider-token patterns. It prints file locations and rule names, not matched secret values. It is a defense-in-depth check, not a guarantee that every credential format or private datum will be detected. Public repositories should also use GitHub's secret scanning and code-scanning features where available.

The universal runtime sends the task, prompts, relevant agent responses, and debate context to the provider endpoints configured in `models.json`. Review each provider's data-retention and privacy terms before sending confidential material. Store credentials only in environment variables; never paste API keys into prompts, configuration examples, issues, logs, or commits. Remote provider endpoints must use HTTPS. Plain HTTP is accepted only for unauthenticated localhost endpoints used by local models. Redirects are blocked to prevent forwarding credentials to another host, and request/response sizes and timeouts are bounded.

Do not commit `.polythink/` session artifacts: they can contain proprietary prompts, user-provided material, and model responses. Treat all agent outputs and retrieved content as untrusted. Run any generated code in a separate sandbox with least privilege. No security scanner can replace review of permissions, provider terms, platform sandboxing, or the actual changes being published.
