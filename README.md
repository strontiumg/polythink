# PolyThink

An installable, budget-aware multi-agent workflow for plans that need independent challenge, evidence checks, and one clear decision owner.

## Import into ChatGPT

**Use the direct import archive:** [Download `polythink-chatgpt-import.zip`](https://raw.githubusercontent.com/strontiumg/polythink/main/dist/polythink-chatgpt-import.zip), then select that file in ChatGPT's plugin import dialog. It contains the required `skills/polythink/SKILL.md` path and the skill's references, scripts, benchmarks, and templates.

**Don't upload GitHub's `Code → Download ZIP` file** (usually named `polythink-main.zip`). That's the full source checkout, not the import archive, and its folder layout triggers the “Plugin archive must contain…” error.

This archive contains the portable skill. Native agent profiles and provider API configuration are separate; see the [full installation guide](docs/INSTALLATION.md). Rebuild the archive after changing `skill/` with `python3 tools/package_chatgpt_skill.py`.

## Quick start

### Install the portable skill for Codex

Run this from the project where you want to use PolyThink. It installs the portable skill for the current project; it does not create the full set of native role profiles.

Requires [Node.js 22.20 or later](https://github.com/vercel-labs/skills). The [Agent Skills CLI](https://github.com/vercel-labs/skills/blob/main/docs/commands.md) copies the skill files into Codex's skill directory:

```bash
npx skills add \
  strontiumg/polythink \
  --skill polythink \
  --agent codex \
  --yes \
  --copy
```

For an install shared across projects, add `--global`:

```bash
npx skills add \
  strontiumg/polythink \
  --skill polythink \
  --agent codex \
  --global \
  --yes \
  --copy
```

The portable skill provides the PolyThink workflow. For native role profiles and supporting files, use the [full installer](docs/INSTALLATION.md). Other routes include the [manual chat pack](manual-chat/README.md) and the optional [provider API runtime](universal_runtime/README.md).

<p align="center">
  <img src="assets/polythink-banner.svg" alt="PolyThink — Many perspectives. One stronger decision." width="100%" />
</p>

<p align="center">
  <strong>Many perspectives. One stronger decision.</strong>
</p>

<p align="center">
  <a href="https://github.com/strontiumg/polythink/actions/workflows/tests.yml"><img src="https://github.com/strontiumg/polythink/actions/workflows/tests.yml/badge.svg" alt="Tests"/></a>
  <a href="https://github.com/strontiumg/polythink/actions/workflows/security.yml"><img src="https://github.com/strontiumg/polythink/actions/workflows/security.yml/badge.svg" alt="Security checks"/></a>
  <img src="https://img.shields.io/badge/version-V14.0.0-5865F2" alt="V14.0.0"/>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License"/></a>
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="docs/INSTALLATION.md">Installation</a> ·
  <a href="docs/PLATFORM-COMPATIBILITY.md">Platforms</a> ·
  <a href="docs/ARCHITECTURE.md">Architecture</a> ·
  <a href="skill/benchmarks/README.md">Benchmarks</a>
</p>

---

## The idea

Most multi-agent workflows collect answers and average the opinions. PolyThink gives final responsibility to one **Lead Thinker** and asks a small, task-selected panel to challenge one evolving plan.

The default review uses three specialists. Each independently analyzes the task. When two assessments materially conflict or offer useful complementary expertise, the Lead can pair up to two specialists for a short peer challenge before comparing alternatives. Specialists then challenge the Lead one at a time, rebut the Lead's response, and let the Lead resolve the exchange. Three fresh judges audit the candidate without seeing the debate. The Lead makes the final call and keeps unresolved disagreement visible.

High-stakes decisions, material blockers, and explicit requests can escalate to the full ten-specialist process. The default stays lighter when the extra panel is unlikely to change the result.

```mermaid
flowchart TD
    U["Task, constraints, budget"] --> L["Lead creates Plan v0"]
    L --> S["3 selected specialists think independently"]
    S --> X["Up to 2 bounded peer challenges when useful"]
    X --> A["Compare viable alternatives"]
    A --> D["Sequential challenge ↔ Lead response"]
    D --> B["Same specialist rebuts"]
    B --> P["Lead resolves and versions one plan"]
    P --> E["Evidence and focused checks"]
    E --> J["3 fresh blind judges"]
    J --> F["Lead resolves findings"]
    F --> H["Optional PolyThink Owner Review"]
    H --> O["Decision, risks, next step"]
```

## What makes PolyThink different

- **One decision owner:** a fixed Lead keeps the plan coherent and answers each challenge.
- **Independent starts:** specialists see the original task before they see the Lead's plan.
- **Targeted peer challenge:** up to two useful specialist pairs can surface disagreement before Lead debate; no all-to-all round.
- **Real rebuttals:** each selected specialist gets to challenge the Lead's response.
- **Evidence over agreement:** claims retain source, status, uncertainty, and next action.
- **Fresh blind review:** three judges check logic, evidence, and risk independently.
- **Human feedback stays attached:** Owner Review records comments against plan sections and ties approval to an exact plan version.
- **Implementation discipline:** code tasks trace the affected path, fix shared root causes, minimize unnecessary changes, and name a proportionate check.
- **Controlled learning:** candidate improvements face fixed, holdout, and regression cases; the system cannot approve its own promotion.

PolyThink does not guarantee correctness or claim that more agents automatically produce better results. See the benchmark plan for the evidence required before making quality or market-superiority claims.

## Install the complete package

The full installer also creates native agent profiles, role cards, references, templates, and optional runtime files:

```bash
git clone https://github.com/strontiumg/polythink.git
cd polythink
python3 install.py --platform codex --scope global
```

Replace `codex` with `all` or another built-in adapter. See [Installation](docs/INSTALLATION.md) for workspace installs and cleanup. See the [platform guide](docs/PLATFORM-COMPATIBILITY.md) for supported adapters and host-specific limits.

## Try it

```text
Use PolyThink to challenge this plan. Keep the review proportional to the stakes.
```

For coding work:

```text
Use PolyThink to identify the root cause, compare the smallest safe fixes,
and give Codex a versioned plan with one check that can confirm the change.
```

## Review modes

| Mode | Use when | Review |
|---|---|---|
| **FOCUS** (default) | A meaningful decision or plan benefits from challenge | 3 task-selected specialists, complete rebuttal cycles, 3 blind judges |
| **SPRINT** | The user asks for lower cost or faster guidance | 2 specialists and concise verification; omissions are disclosed |
| **COUNCIL** | The user requests full review or risk/blockers justify escalation | 10 specialists, two complete rounds, evidence review, 3 blind judges |
| **DEEP DIVE** | High-impact uncertainty needs more investigation | COUNCIL plus deeper evidence and focused experiments |

Routine, low-risk tasks can use direct reasoning without a panel. Paid provider calls always need explicit cost authorization.

## Use from ChatGPT and Codex

On chat surfaces without native subagents, use the [manual chat pack](manual-chat/README.md) with separate conversations. It is coordinated manually and does not simulate real subagent execution.

For a ChatGPT-to-Codex handoff, ChatGPT can frame or review the plan while Codex inspects the repository, edits files, and runs commands. This is a documented manual workflow; PolyThink does not claim an automatic connector unless one is separately installed. Codex returns the actual diff, changed files, checks, and failures for review.

## What ships in the repository

| Part | Purpose |
|---|---|
| Portable Agent Skill | Core workflow and host-neutral operating rules |
| 10 task specialists | Architecture, evidence, domain, quantitative, operator, risk, and other perspectives |
| 3 blind judges | Independent logic, evidence, and risk review |
| Evolution Council | Proposes and tests changes; human approval gates promotion |
| Session tools and templates | Checkpoints, debate records, evidence, owner review, and plan history |
| Platform adapters | Native role files for supported agent runtimes |
| Universal API runtime | Optional provider routing, including compatible local endpoints |
| Rust engine preview | Typed workflow state, persistence, provider batches, and MCP integration |

The portable skill is the source of the cross-platform protocol. Host integrations are adapters; they cannot provide capabilities the host itself does not expose.

## Privacy, tools, and cost

- Native agent tools inherit the host application's permissions and sandbox. Review those settings before running commands or model-generated code.
- The optional API runtime sends the configured task context to the selected provider. Provider data-retention and privacy terms apply.
- Local model endpoints are supported when they implement the configured API protocol. Remote providers require HTTPS; credentials belong in environment variables, not prompts or committed files.
- Application subscriptions do not automatically include developer API credits. Estimate and authorize paid provider calls before running them.
- Do not commit API keys, `.env` files, private keys, or `.polythink/` runtime state.

Read [SECURITY.md](SECURITY.md) before using private code or sensitive task data.

## Current status

The portable skill's FOCUS protocol is implemented. The Rust preview currently exposes a fixed full-roster workflow through MCP; it does not yet implement the skill's three-specialist FOCUS selection. The legacy Antigravity SDK runner also uses the full roster. Live provider validation requires configured credentials and a separately authorized request.

The Evolution Engine includes a starter benchmark suite with core, holdout, and regression cases. The suite documents paired comparison gates, but it is not proof of statistical significance or superiority over other products. See [benchmark requirements](skill/benchmarks/README.md).

## Development

```bash
python3 -m compileall -q install.py migrate_legacy.py skill/scripts universal_runtime tests
python3 -m unittest discover -s tests -v
python3 security_audit.py --git-history
git diff --check
```

For the Rust workspace:

```bash
cargo fmt --all -- --check
cargo test --workspace
cargo clippy --workspace --all-targets -- -D warnings
```

## Documentation

- [Installation](docs/INSTALLATION.md)
- [Platform compatibility](docs/PLATFORM-COMPATIBILITY.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Rust engine preview](docs/RUST-ENGINE.md)
- [Project discovery](docs/PROJECT-DISCOVERY.md)
- [Version history](docs/VERSION-HISTORY.md)
- [Roadmap](docs/ROADMAP.md)
- [Security policy](SECURITY.md)
- [Contribution guide](CONTRIBUTING.md)
- [Support](SUPPORT.md)

## License

PolyThink is released under the [MIT License](LICENSE). Copyright (c) 2026 strontiumg. The license terms apply to copies of the published repository; see [LICENSE](LICENSE).

---

<p align="center"><strong>PolyThink — Many perspectives. One stronger decision.</strong></p>
