# PolyThink

<p align="center">
  <img src="assets/polythink-banner.svg" alt="PolyThink — Many perspectives. One stronger decision." width="100%" />
</p>

<p align="center">
  <strong>Many perspectives. One stronger decision.</strong><br/>
  A portable, budget-aware multi-agent reasoning system built around one fixed Lead, a task-selected specialist panel, complete rebuttal cycles, blind review, and benchmark-gated self-improvement.
</p>

<p align="center">
  <a href="https://github.com/strontiumg/polythink/actions/workflows/tests.yml"><img src="https://github.com/strontiumg/polythink/actions/workflows/tests.yml/badge.svg" alt="Tests"/></a>
  <a href="https://github.com/strontiumg/polythink/actions/workflows/security.yml"><img src="https://github.com/strontiumg/polythink/actions/workflows/security.yml/badge.svg" alt="Security checks"/></a>
  <img src="https://img.shields.io/badge/version-V14.0.0-5865F2" alt="Release V14.0.0"/>
  <img src="https://img.shields.io/badge/agent%20profiles-25-0EA5A4" alt="25 agent profiles"/>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB" alt="Python 3.11+"/>
  <img src="https://img.shields.io/badge/Rust%20engine-preview%200.1.0-orange" alt="Rust engine preview 0.1.0"/>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License"/></a>
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="docs/INSTALLATION.md">Installation</a> ·
  <a href="docs/VERSION-HISTORY.md">Version history</a> ·
  <a href="docs/ARCHITECTURE.md">Architecture</a> ·
  <a href="CONTRIBUTING.md">Contribute</a>
</p>

---

## What is PolyThink?

Most agent workflows ask several models for answers and combine the responses. PolyThink uses a stricter process, with an adaptive panel so ordinary decisions do not pay for the full review:

**One Lead Thinker owns one evolving plan. Three task-selected specialists challenge that same Lead individually by default. The Lead answers each challenge, the same specialist rebuts the answer, and the Lead revises the plan before moving on.** Higher-stakes decisions, blockers, or explicit requests escalate to the full ten-specialist roster and another complete round.

The team does not vote the answer into existence. It tests assumptions, preserves unresolved disagreements, checks evidence, and sends the final candidate to three fresh blind judges.

A separate Evolution Engine reviews completed work and can propose improvements to PolyThink itself. Candidate changes must pass benchmarks and regression checks; production changes require explicit human approval.

### The core loop

```mermaid
flowchart TD
    U["User task"] --> L["Fixed Lead creates Plan V0"]
    L --> I["3 selected specialists think independently"]
    I --> A["Compare alternative plans"]
    A --> D["Agent challenges the same Lead"]
    D --> R["Lead responds"]
    R --> B["Same agent rebuts"]
    B --> P["Lead revises the plan"]
    P --> N{"More agents or another round?"}
    N -- "Yes" --> D
    N -- "No" --> J["3 fresh blind judges"]
    J --> F["Lead resolves findings and finalizes"]
    F --> CR["Optional Owner Review"]
    CR --> M["Meta-Evaluator reviews process"]
    M --> E["Optional Evolution Engine"]
    E --> Q["Benchmark, regression, human approval"]
```

## Why use it?

- **Independent first-pass thinking:** specialists receive the original task before seeing the Lead's proposed solution.
- **One-to-one adversarial debate:** every specialist argues with the same Lead instead of being lost in a group discussion.
- **Same-agent rebuttals:** an agent can challenge the Lead's response and inspect the revised plan.
- **Alternative plans:** competing approaches are compared before the system converges.
- **Evidence discipline:** facts, assumptions, predictions, and unverified claims are kept distinct.
- **Blind final review:** three fresh judges inspect the candidate without inheriting the debate history.
- **PolyThink Owner Review:** users comment on labeled plan sections; the Lead records dispositions and ties approval to a specific plan version.
- **Cost-aware escalation:** start with three relevant specialists, then expand the panel or add a full round only when risk, evidence gaps, or unresolved objections justify it.
- **Controlled self-improvement:** the Evolution Council proposes changes; benchmarks and human approval gate promotion.
- **Cross-platform core:** one skill and role library can be used across a growing range of coding agents.

## Quick start

### Option A — Install the skill into compatible agents

Requires Node.js and the open-source [skills CLI](https://github.com/vercel-labs/skills). From your project directory:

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

Install to your user account instead of the current project by adding `--global` (or `-g`). The CLI supports many additional agents, including Cline, Roo Code, Kilo Code, Kiro CLI, Zed, Goose, Amp, Continue, Windsurf, AiderDesk, Augment, OpenHands, Pi, Warp, and others. See [Installation](docs/INSTALLATION.md) and the [current supported-agent list](https://github.com/vercel-labs/skills/blob/main/docs/agents.md).

### Option B — Install the complete PolyThink package

This installs the skill, the 25 canonical role cards, platform-specific agent profiles for the supported adapters, references, templates, and runtime files.

```bash
git clone https://github.com/strontiumg/polythink.git
cd polythink

# Install native adapters for all platforms supported by install.py
python3 install.py --platform all --scope global
```

For project-local installation, use:

```bash
python3 install.py --platform all --scope workspace --root "/path/to/your/project"
```

To install only one native adapter, replace `all` with `antigravity`, `claude-code`, `codex`, `gemini-cli`, `github-copilot`, `opencode`, `cursor`, or `grok`.

> **Important:** The skills CLI installs the portable skill. The PolyThink installer additionally creates the canonical 25 role cards and host-native profile files for its built-in adapters. On hosts without native subagents, use separate sessions/manual coordination or the optional API runtime. A skill cannot create platform capabilities that the host does not expose.

## Supported platforms

| Platform | Skill installation | Full native role profiles from `install.py` | Notes |
|---|---|---:|---|
| Claude Code | Native | Yes | Skill plus 25 Claude subagent profiles |
| OpenAI Codex | Native | Yes | Skill plus 25 TOML agent profiles |
| Google Antigravity | Native | Yes | Skill plus 25 custom subagents |
| Gemini CLI | Native | Yes | Skill plus 25 local agent profiles |
| GitHub Copilot | Native | Yes | Skill plus 25 custom agent files; delegation varies by surface |
| OpenCode | Native | Yes | Skill plus 25 subagent profiles |
| Cursor | Native | Yes | Skill plus 25 custom subagents |
| Grok Build | Native | Yes | Agents Window and Terminal UI layouts |
| Cline, Roo, Kilo, Kiro, Zed, Goose, Amp, Continue, Windsurf, and more | Via skills CLI / compatible Agent Skills path | Host-dependent | Skill is portable; configure native agent roles separately where supported |
| Standard chat products | Manual chat pack | No | Use separate conversations and coordinate manually |

See [the full platform guide](docs/PLATFORM-COMPATIBILITY.md) for exact installation commands, supported agent IDs, and host limitations.

## What is included?

| Component | Purpose |
|---|---|
| 1 fixed Lead Thinker | Owns the plan, replies to every challenge, and makes the final decision |
| 10 task specialists | Independent perspectives, challenges, alternatives, and rebuttals |
| 3 blind judges | Independent logic, evidence, and risk review |
| 1 Meta-Evaluator | Reviews the quality of the reasoning process |
| 1 Evolution Lead + 10 specialists | Propose and debate improvements to PolyThink |
| Evidence ledger and plan history | Trace claims, objections, decisions, and revisions |
| Benchmark and regression tools | Compare candidate improvements with a baseline |
| Universal API runtime | Route roles to supported model-provider APIs |
| Platform adapters | Translate canonical role cards into host-specific formats |

The 25 profiles are: 10 task specialists, 3 blind judges, 1 task Meta-Evaluator, 1 Evolution Lead, and 10 Evolution Council specialists.

## Self-improvement, with guardrails

PolyThink's Evolution Engine follows a candidate-only process:

1. Review completed task records and externally observed outcomes.
2. Diagnose recurring weaknesses in reasoning, prompts, routing, or orchestration.
3. Have the Evolution Council debate a concrete improvement proposal.
4. Build an isolated candidate version.
5. Evaluate it against the same benchmark suite and a holdout set.
6. Run regression and security checks.
7. Require explicit human approval before promotion.
8. Preserve rollback information.

PolyThink does not silently rewrite its production instructions, grant itself new permissions, or retrain the underlying model weights. See [the Evolution Engine design](docs/ARCHITECTURE.md#evolution-engine).

## Model providers and API runtime

The optional universal runtime supports the Anthropic Messages API and OpenAI-compatible Chat Completions endpoints. It can route different roles to configured providers such as Anthropic, OpenAI, xAI, OpenRouter, Gemini, Mistral, or local Ollama endpoints when the endpoint implements the configured protocol.

API use requires separate developer credentials and is billed by each provider. Application subscriptions do not automatically include API credits. Never commit `models.json`, API keys, session records, or private task data.

The current API runner performs text-only, stateless requests and reconstructs logical continuity from saved exchanges. Native host tools, browser automation, shell access, and MCP tools are not automatically available to the API runner.

## Rust Engine Preview 0.1.0

PolyThink is beginning a hybrid Rust migration. The existing Markdown skill, 25 role cards, and platform adapters remain intact. The Rust workspace adds a typed debate state machine, SQLite persistence, a CLI, an MCP stdio server, asynchronous Anthropic/OpenAI-compatible provider clients, bounded agent-task scheduling, role-based model routing, and an optional full Lead-versus-ten-specialist workflow through MCP.

**Current scope:** the Rust preview can execute the task-solving loop through `polythink_run_full_workflow`: Lead Plan V0, ten independent assessments, alternative-plan synthesis, sequential one-to-one debates with same-agent rebuttals, three blind judges, final Lead synthesis, and Meta-Evaluator. This MCP workflow remains the explicit full-review path; the adaptive three-specialist default currently applies to the portable skill protocol, not this Rust tool. The separate Evolution Council and benchmark-gated system promotion remain on the V14 Python baseline while the Rust migration continues. The full two-round run is approximately 97 provider calls and requires explicit cost authorization.

Build and test:

```bash
cargo fmt --all -- --check
cargo test --workspace
cargo clippy --workspace --all-targets -- -D warnings
cargo build --workspace --release
```

See [Rust Engine Preview](docs/RUST-ENGINE.md) for installation, MCP configuration, and migration stages.

## Version history

PolyThink began as a simple Lead-versus-agents debate concept and grew into a cross-platform system with controlled self-improvement.

| Milestone | What changed |
|---|---|
| V0 | Original concept: one Lead, ten specialists, individual challenges, same-agent rebuttals, and iterative plan revision |
| V1–V8 | Pre-release design exploration; protocol and architecture were refined, but individual source snapshots were not preserved |
| V9 | First packaged implementation: Lead + 10 specialists, agent roles, debate flow, evidence/scoring helpers, and Antigravity runtime |
| V10 | Reliability upgrade: complete two-round exchanges, alternative-plan comparison, three fresh blind judges, Meta-Evaluator, checkpoints, and recovery design |
| V11 | Evolution Engine: separate Evolution Council, persistent learning records, candidate evaluation, human approval, and rollback |
| V12 | Universal portability architecture and platform adapters |
| V13 | Expanded native integrations and broader Agent Skills compatibility |
| V14.0.0 | PolyThink rebrand, universal cross-platform package, provider routing, repository security hardening, and automated CI checks |

The detailed, transparent timeline—including what is known and what was not preserved—is in [Version History](docs/VERSION-HISTORY.md). V0–V8 are design milestones, not claimed public software releases.

## Rust migration status

| Component | Status |
|---|---|
| Core debate engine | Implemented |
| Provider routing and bounded agent execution | Implemented |
| Full Lead + 10-agent workflow | Implemented |
| SQLite persistence and checkpoints | Implemented |
| MCP task workflow | Implemented |
| Evolution Lead + ten-member Council | Implemented |
| Paired benchmark evaluator | Implemented |
| Approval-gated candidate promotion and rollback | Implemented; human approval required |
| Native project MCP bridges | Implemented for eight hosts; unit-tested |
| Grok Build MCP bridge | Implemented through `.cursor/mcp.json`; uses `.cursor/agents/` for agent profiles |
| Live provider smoke-test harness | Implemented; real request requires credentials and explicit execution |
| Live authenticated provider validation | Pending user-configured secrets and paid smoke-test run |
| IDE end-to-end validation across supported host versions | Pending |

## Documentation

- [Installation guide](docs/INSTALLATION.md)
- [Platform compatibility matrix](docs/PLATFORM-COMPATIBILITY.md)
- [Architecture and agent roles](docs/ARCHITECTURE.md)
- [Rust Engine and Evolution migration](docs/RUST-ENGINE.md)
- [Rust live provider smoke tests](crates/polythink-providers/LIVE-TESTING.md)
- [Version history: V0 to V14](docs/VERSION-HISTORY.md)
- [Release process](docs/RELEASING.md)
- [Roadmap](docs/ROADMAP.md)
- [Security policy](SECURITY.md)
- [Security review](SECURITY-REVIEW.md)
- [Contributing](CONTRIBUTING.md)
- [Support](SUPPORT.md)
- [Project discovery and adoption checklist](docs/PROJECT-DISCOVERY.md)

## Development and validation

PolyThink's automated checks run on Python 3.11, 3.12, and 3.13. Run the offline test suite from the repository root:

```bash
python3 -m compileall -q install.py migrate_legacy.py skill/scripts universal_runtime tests
python3 -m unittest discover -s tests -v
python3 security_audit.py --git-history
git diff --check
```

The Antigravity SDK workflow uses the host's workflow format and is not ordinary Python source; it is validated separately rather than passed to `compileall`.

## Security and privacy

Review [SECURITY.md](SECURITY.md) before using PolyThink with private code or sensitive task data. The API runtime sends prompts and task context to the providers configured by the user. Each provider's retention, training, and privacy terms apply.

The repository's security checks are automated hygiene checks, not a guarantee that every vulnerability or secret can be detected. Do not place credentials in prompts, role cards, logs, issue reports, or committed configuration.

## Help PolyThink reach more developers

If PolyThink is useful, the most valuable support is practical: try it, report reproducible issues, contribute a tested platform adapter, share a real workflow, or write an honest review. A GitHub star helps other developers discover the project, but stars should reflect genuine use—never use bots, purchased stars, or coordinated fake engagement.

**Try it in one project. Tell us what worked, what failed, and which agent host you want supported next.**

## License

PolyThink is released under the [MIT License](LICENSE). Copyright (c) 2026 strontiumg. The license permits use, copying, modification, distribution, sublicensing, and sale, subject to preserving the copyright and permission notice. The software is provided without warranty; see the full license text for the terms.

---

<p align="center">
  <strong>PolyThink — Many perspectives. One stronger decision.</strong><br/>
  <a href="https://github.com/strontiumg/polythink">GitHub repository</a>
</p>
