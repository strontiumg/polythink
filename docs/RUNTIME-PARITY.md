# Python/Rust runtime parity

## Current architecture

PolyThink currently has multiple Python execution surfaces and a Rust engine:

- `sdk_runtime/` runs the Antigravity SDK workflow with persistent workflow handles, checkpoints, and host-provided agents/tools.
- `universal_runtime/` runs a provider-neutral workflow through stateless API calls and transcript reconstruction.
- `crates/polythink-core` defines the Rust task/session domain model and debate state machine.
- `crates/polythink-runtime` handles Rust provider routing and bounded model calls.
- `crates/polythink-workflow` implements the Rust Lead/specialist/judge workflow.
- `crates/polythink-memory` persists Rust session snapshots in SQLite.

These are related implementations, not interchangeable execution engines. In particular, the SDK workflow's persistence and tool model differs from the provider-neutral runtime and Rust runtime. This document does not claim full workflow parity.

## Shared contract v1

The first parity boundary is deliberately narrow and testable:

1. **TaskSpec normalization**
   - `objective` must be a string containing non-whitespace text.
   - The objective is trimmed.
   - `success_criteria` and `constraints` default to empty arrays.
   - Both arrays must contain strings.
   - Their string contents and ordering are preserved.
2. **Canonical role roster**
   - Ten task specialists.
   - Three blind judges.
   - One process-only Meta-Evaluator.
   - IDs and order are checked against one shared fixture.

Canonical fixtures:

- `contracts/v1/task-spec.json`
- `contracts/v1/agent-roster.json`

Python runners use `polythink_contracts.normalize_task_spec`. Rust tests exercise `polythink_core::TaskSpec::new` against the same JSON fixture. Python and Rust workflow tests compare their role IDs and order to the same roster fixture.

## CI enforcement

The `Python/Rust contract parity` job runs:

- Python contract tests.
- Rust core and workflow contract tests.

The regular Python matrix and Rust workspace CI continue to run independently. Live provider credentials are not required for these contract tests.

## What this does not prove

Passing these tests proves agreement on the shared TaskSpec normalization and canonical role roster only. It does not prove that:

- SDK, provider-neutral, and Rust workflows produce identical plans.
- Provider routing, retries, timeouts, token accounting, or concurrency are identical.
- Session/checkpoint formats are interchangeable.
- SQLite persistence and Python artifact persistence have equivalent recovery semantics.
- Model outputs are deterministic across providers or runtimes.

## Next parity stages

1. **Session envelope:** define versioned, lossless interchange fixtures for task metadata, lifecycle status, timestamps, plan history, and completion state.
2. **Workflow event contract:** define canonical events for plan creation/revision, independent assessment, challenge, Lead response, rebuttal, resolution, blind audit, and meta-evaluation.
3. **Failure semantics:** compare partial results, provider errors, timeout handling, cancellation, and checkpoint/recovery behavior.
4. **Deterministic acceptance harness:** replay fixed mock-provider responses through each supported runtime and compare normalized event traces, not generated prose.
5. **Operational parity:** compare concurrency limits, cost/usage fields, artifact paths, and recovery guarantees.

Do not advertise full Python/Rust parity until the relevant stage has shared fixtures, tests in each implementation, and CI enforcement.
