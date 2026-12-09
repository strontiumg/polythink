# Changelog

Significant changes to PolyThink are documented here.

For the complete development story, including the original V0 concept and the pre-release design phase, see [Version History](docs/VERSION-HISTORY.md).

## Unreleased

- Added the Rust Evolution Lead and ten-member Evolution Council with isolated candidate generation and sequential adversarial review.
- Added the paired benchmark evaluator, human-approval promotion gate, release backups and rollback.
- Added native project MCP bridge installation for seven verified hosts; Grok Build retains its native adapter.
- Added Evolution Council and proposal retrieval MCP tools plus CLI commands for benchmark evaluation, promotion, rollback and host setup.
- Added manual-only OpenAI and Anthropic live provider smoke tests guarded by explicit paid-call acknowledgement.

- Added the initial Rust Engine Preview 0.1.0 workspace alongside the V14 skill and platform adapters.
- Added async Anthropic Messages and OpenAI-compatible provider clients with redirect, credential, size, timeout, and endpoint validation.
- Added bounded agent-task scheduling with per-agent cancellation, timeout outcomes, and roster-order result preservation.
- Added the full Rust Lead-versus-ten workflow: independent assessments, alternative-plan synthesis, two rounds of bilateral debate, blind judges, final Lead synthesis, and Meta-Evaluator.
- Added partial-session checkpoints and a mandatory provider-cost authorization field on MCP model-call tools.
- Made the full-workflow MCP response compact; the full transcript remains available by session ID.
- Added role-based model routing that dispatches each configured agent prompt to its selected provider/model pair.
- Exposed optional provider-backed agent batches through the Rust MCP server when `.polythink/runtime.json` is configured.
- Added typed Lead-agent debate state, SQLite persistence, a CLI, and an MCP stdio server.
- Added Rust CI checks for formatting, tests, Clippy, and release builds.
- Adopted the MIT License for the repository.

- Improved repository landing page and navigation.
- Added installation instructions for the built-in adapters and a broader Agent Skills ecosystem.
- Added V0–V14 historical timeline with explicit distinction between concept milestones and preserved software releases.
- Added platform compatibility matrix, architecture guide, adoption checklist, issue forms, and pull-request template.

## V14.0.0 — Universal Cross-Platform Edition

- Rebranded Multi-Thinker as PolyThink.
- Added consistent `polythink` skill slug, `pt-*` agent IDs, and `.polythink/` shared state directory.
- Unified the universal skill, role cards, provider runtime, platform adapters, and manual-chat workflow.
- Added Gemini CLI and GitHub Copilot native adapters.
- Added provider endpoint validation, secret-handling protections, bounded request/response controls, and GitHub security workflows.
- Added security preflight and automated cross-platform tests.

## V13 — Universal platform expansion

- Expanded platform adapters and skill-installation compatibility.
- Improved shared runtime packaging and multi-platform installer behavior.
- Added more Agent Skills-compatible hosts and generic/manual-chat paths.

## V12 — Portability architecture

- Established a shared platform-independent skill and canonical role-card model.
- Added adapter-driven installation and universal provider-routing direction.
- Added migration support and portable manual-chat workflow.

## V11 — Evolution Engine

- Added an Evolution Lead and ten-member Evolution Council.
- Added persistent learning and performance records.
- Added isolated candidate creation, benchmarking, approval gates, and rollback.

## V10 — Reliability upgrade

- Completed the two-round Lead-to-agent challenge/response/rebuttal cycle.
- Added alternative-plan competition and three fresh blind judges.
- Added a task Meta-Evaluator, plan history, checkpoints, and stronger tests.

## V9 — First packaged implementation

- Packaged the original Lead + ten-specialist concept.
- Added agent role files, debate instructions, helper scripts, evidence/scoring artifacts, and an Antigravity-oriented workflow.

## V0–V8 — Concept and design phase

- V0 records the original Lead-versus-ten-agents concept.
- V1–V8 were iterative design discussions before the first preserved package. Individual source snapshots and verified per-version release notes were not retained, so they are not presented as separately shipped releases.
