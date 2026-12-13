# PolyThink

An installable, budget-aware multi-agent workflow for plans that need independent challenge, evidence checks, and one clear decision owner.

## Import into ChatGPT

**Use the direct import archive:** [Download `polythink-chatgpt-import.zip`](https://raw.githubusercontent.com/strontiumg/polythink/main/dist/polythink-chatgpt-import.zip), then select that file in ChatGPT's plugin import dialog. It contains the required `skills/polythink/SKILL.md` path and the skill's references, scripts, benchmarks, and templates.

**Don't upload GitHub's `Code → Download ZIP` file** (usually named `polythink-main.zip`). That's the full source checkout, not the import archive, and its folder layout triggers the “Plugin archive must contain…” error.

The portable skill workflow is the same in the ChatGPT bundle and an installed skill when they come from the same repository revision. The smaller bundle is scoped to ChatGPT's importer; it does not include optional native role profiles, provider runtimes, or the Rust workspace. The full GitHub source ZIP includes those project files, so archive size alone does not indicate different core skill behavior.

Native agent profiles and provider API configuration are separate; see the [full installation guide](docs/INSTALLATION.md). Rebuild the archive after changing `skill/` with `python3 tools/package_chatgpt_skill.py`.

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

PolyThink is not the default for every task. Routine, low-risk work should use the host's direct reasoning; start FOCUS only when a decision or plan could materially benefit from independent challenge. FOCUS starts with three specialists, uses peer challenge only when useful, then runs complete rebuttal cycles and three fresh blind reviews. The Lead owns the final decision and keeps unresolved disagreement visible. Before starting, state the selected mode, expected steps, and known cost/latency limits; never imply that review steps ran when the host cannot provide them.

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

## Optional: install native roles and runtimes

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
| **DIRECT** (routine default) | Routine, reversible, low-risk work | No panel; normal host reasoning |
| **FOCUS** | A meaningful decision or plan benefits from challenge | 3 task-selected specialists, rebuttals, 3 blind judges |
| **SPRINT** | The user prioritizes speed or cost | Reduced two-specialist review; omissions disclosed |
| **COUNCIL** | Full review is requested or escalation is justified | 10 specialists, two complete rounds, evidence review, 3 blind judges |
| **DEEP DIVE** | High-impact uncertainty needs more investigation | COUNCIL plus deeper evidence and focused experiments |

Routine, low-risk tasks should use direct reasoning without a panel. Choose FOCUS only when expected decision value justifies the added calls and latency. SPRINT is a deliberately reduced review when the user prioritizes speed or cost; disclose omitted checks. COUNCIL and DEEP DIVE are opt-in escalations. Paid provider calls always need explicit cost authorization.

## First run

Try this on a reversible, non-sensitive planning decision:

```text
Use PolyThink FOCUS to choose a minimal, accessible landing-page layout for a new developer tool. Constraints: one page, no paid services, mobile-first, and implementable by one developer in a day. Return the selected plan, trade-offs, and unresolved risks.
```

See the [paired blind pilot](docs/PAIRED-EVAL-PILOT.md) for the task, three approaches, review cycles, blind scores, limitations, and unavailable measurements. It is a single hypothetical planning task, not evidence of general superiority. The earlier [qualitative example](docs/EXAMPLE-RUN.md) is a separate reduced trial.

## Use from ChatGPT and Codex

On chat surfaces without native subagents, use the [manual chat pack](manual-chat/README.md) with separate conversations. It is coordinated manually and does not simulate real subagent execution.

For a ChatGPT-to-Codex handoff, ChatGPT can frame or review the plan while Codex inspects the repository, edits files, and runs commands. This is a documented manual workflow; PolyThink does not claim an automatic connector unless one is separately installed. Codex returns the actual diff, changed files, checks, and failures for review.

## What is core and what is optional

| Part | Purpose |
|---|---|
| Portable Agent Skill | Core workflow and host-neutral operating rules |
| Role cards and portable templates | Optional supporting material for expanded/manual workflows |
| Native platform adapters | Optional platform-specific role files; capabilities vary by host |
| Universal API runtime | Optional provider routing; uses separate API credentials and may cost money |
| Rust engine preview | Optional implementation with typed workflow state, persistence, provider batches, and MCP integration |
| Evolution Council and benchmark tools | Optional system-improvement workflow; proposals require evaluation and human approval |

Start with the portable skill. Add a runtime or adapter only when you need its specific capability. The portable skill remains the cross-platform protocol source; integrations cannot provide capabilities the host itself does not expose.

## Privacy, tools, and cost

- Native agent tools inherit the host application's permissions and sandbox. Review those settings before running commands or model-generated code.
- The optional API runtime sends the configured task context to the selected provider. Provider data-retention and privacy terms apply.
- Local model endpoints are supported when they implement the configured API protocol. Remote providers require HTTPS; credentials belong in environment variables, not prompts or committed files.
- Application subscriptions do not automatically include developer API credits. Estimate and authorize paid provider calls before running them.
- Do not commit API keys, `.env` files, private keys, or `.polythink/` runtime state.

Read [SECURITY.md](SECURITY.md) before using private code or sensitive task data.

## Current status

The portable skill defines DIRECT, FOCUS, SPRINT, COUNCIL, and DEEP DIVE. The Rust preview currently exposes a fixed full-roster workflow through MCP; it does not yet implement FOCUS selection. The legacy Antigravity SDK runner also uses the full roster. Live provider validation requires configured credentials and a separately authorized request.

The Evolution Engine includes a starter benchmark suite with core, holdout, and regression cases. A single-task, three-arm blinded pilot is now documented in [the paired pilot report](docs/PAIRED-EVAL-PILOT.md); it is too small to establish general performance or superiority. See the [paired evaluation protocol](skill/benchmarks/README.md) for the larger study required before making broad claims.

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
