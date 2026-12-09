# PolyThink version history: V0 to V14

This timeline documents how the original idea became PolyThink. It distinguishes **concept milestones** from **packaged software milestones**. We do not invent separate release notes for versions whose source snapshots or exact change records were not preserved.

## At a glance

```text
V0       Original Lead-versus-ten-agents concept
V1–V8    Pre-release design exploration
V9       First packaged implementation
V10      Reliability, blind review, and complete debate cycles
V11      Evolution Engine and benchmark-gated self-improvement
V12      Portable cross-platform architecture
V13      Expanded agent-host compatibility
V14.0.0  PolyThink rebrand and universal release
```

## Concept phase

### V0 — Original idea

The initial request defined the principle that still distinguishes PolyThink:

- One Lead Thinker creates and owns the plan.
- Ten independent agents receive the same task.
- Each agent challenges the same Lead individually.
- The Lead responds to each point.
- The same agent can rebut the Lead's response.
- The Lead revises the plan after each exchange.
- The process repeats until the strongest defensible plan remains.

The goal was not a group chat or a majority vote. It was a structured, repeated improvement loop centered on one persistent Lead.

### V1–V8 — Design exploration (pre-release)

These were iterative design discussions and refinements before the first preserved packaged implementation. The broad design matured to include specialist role separation, independent thinking, adversarial debate, evidence checks, alternative plans, final review, memory, and controlled learning.

**Historical accuracy note:** Individual V1, V2, … V8 source archives and reliable per-version change logs were not retained. We therefore document V1–V8 as one pre-release design phase rather than assigning specific features to individual numbers without evidence.

## Packaged implementation phase

### V9 — First packaged implementation

The first preserved installable package turned the concept into an Antigravity-oriented skill and runtime.

Main capabilities:

- One fixed Lead Thinker.
- Ten named specialist profiles.
- Individual Lead-to-agent debate structure.
- Role definitions and shared planning instructions.
- Evidence ledger and supporting helper scripts.
- An optional SDK-oriented workflow path.
- Installation packaging and usage documentation.

V9 established the first practical form of the system.

### V10 — Reliability and independent review

V10 focused on making the debate process more complete and less vulnerable to shallow consensus.

Improvements:

- Completed two-round Lead-agent exchanges, including same-agent rebuttals.
- Fixed a round-two workflow defect.
- Added alternative-plan comparison.
- Added three fresh blind judges for independent final review.
- Separated the task Meta-Evaluator from solution judges.
- Added plan-version history and structured review artifacts.
- Added checkpoint/recovery design and stronger validation tests.
- Clarified which workflow behaviors are native-host capabilities and which belong to the optional SDK runtime.

### V11 — Evolution Engine

V11 introduced a separate system-improvement process.

Improvements:

- One Evolution Lead and ten Evolution Council specialists.
- Persistent lessons, outcome records, and agent-performance observations.
- Candidate-only prompt and architecture changes.
- Benchmark comparison against an existing baseline.
- Regression checks and isolated candidate directories.
- Explicit human approval before promotion.
- Rollback support.
- Separation between task-solving and system-evolution work.

### V12 — Universal portability architecture

V12 moved the project beyond a single Antigravity-first package.

Improvements:

- Shared platform-independent skill and canonical role cards.
- Adapter-based installation architecture.
- Universal model-provider routing direction.
- Manual-chat workflow for products without subagents.
- Migration path for existing PolyThink/Multi-Thinker state.
- Shared storage and role identity conventions.

### V13 — Expanded platform compatibility

V13 expanded the supported ecosystem.

Improvements:

- Added Gemini CLI and GitHub Copilot adapters.
- Added or refined adapters for Claude Code, Codex, Antigravity, OpenCode, Cursor, and Grok Build.
- Added generic Agent Skills installation.
- Added broader cross-platform install/merge behavior.
- Added universal API-provider routing configuration.
- Added platform compatibility documentation and installation tests.

### V14.0.0 — PolyThink Universal

V14 renamed and consolidated the project as PolyThink.

Improvements:

- Canonical product name: PolyThink.
- Skill slug: `polythink`.
- Canonical agent IDs: `pt-*`.
- Shared state directory: `.polythink/`.
- Universal cross-platform package and common role library.
- Anthropic Messages and OpenAI-compatible API protocols in the optional runtime.
- Stronger endpoint validation and credential-handling rules.
- Redirect blocking and bounded provider requests/responses.
- Runtime state path restrictions.
- Git working-tree, index, and history security scanner.
- GitHub Actions for tests, repository preflight, and CodeQL analysis.
- Updated security, brand, installation, migration, and contribution documentation.

### Rust Engine Preview 0.1.0 — Parallel implementation

This preview line runs alongside V14; it is not a replacement V15 release.

- Added a Cargo workspace with eight crates: core, memory, providers, orchestrator, runtime, workflow, MCP, and CLI.
- Added a typed task/session domain model and plan-version history.
- Added the fixed-Lead debate state machine with same-agent rebuttals and ordered resolution.
- Added three blind-audit records and a process-only Meta-Evaluation gate before session completion.
- Added local SQLite persistence and partial-workflow checkpoints.
- Added async Anthropic Messages and OpenAI-compatible provider clients, environment-based credential lookup, endpoint/redirect/size/time limits, role-based model routing, and bounded concurrency.
- Added the full task-solving workflow: independent specialist assessments, alternative-plan synthesis, sequential one-to-one debate rounds, blind judges, final Lead synthesis, and Meta-Evaluator.
- Added MCP tools for state management, role-routed agent batches, and full task execution; provider-cost authorization is required.
- Added a CLI, Rust CI checks, and MIT licensing.

The Evolution Council, benchmark-gated system promotion, native host subagent bridges, and live authenticated provider tests remain future Rust migration work. V14 remains available as the supported baseline for those capabilities.

## What is not claimed

- V0–V8 are not represented as public Git tags or independently installable releases.
- V14 does not retrain model weights and is not a claim of AGI.
- Ten agent profiles do not guarantee ten different model families. Model diversity requires distinct model configurations and credentials.
- Native subagent execution depends on the selected host, its model access, tools, permissions, and concurrency limits.
- Automated tests do not replace live authenticated tests on every host.

## Current release

The current published package version is recorded in `package-version.json`. See [GitHub commits](https://github.com/strontiumg/polythink/commits/main) for source changes and GitHub Releases for tagged release artifacts when published.
