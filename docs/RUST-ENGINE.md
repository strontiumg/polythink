# PolyThink Rust Engine — Preview 0.1.0

## Status

PolyThink now has a hybrid Rust implementation alongside the established V14 Python runtime, Markdown skill, 25 role cards, installer, and platform adapters. The Rust preview is a parallel implementation; it does not replace or delete the V14 baseline.

The Rust workspace includes:
- a typed task/session model and ordered debate state machine;
- local SQLite persistence and checkpoint recovery;
- async Anthropic Messages and OpenAI-compatible Chat Completions clients;
- role-to-provider/model routing;
- bounded async agent scheduling;
- the complete task-solving sequence exposed through MCP;
- a CLI and MCP stdio server.

The Rust task workflow performs provider API calls using the role routes and prompt cards. It does **not** launch host-native agent sessions or inherit the IDE's browser, shell, filesystem, or other local tools. The Evolution Council, benchmark-gated candidate promotion, and native host bridges remain on the V14 path while their Rust equivalents are developed.

## Architecture

```text
                     User task
                         |
                  Rust MCP server
                         |
                polythink-workflow
                         |
              One fixed Lead Thinker
                         |
       +-----------------+-----------------+
       |                 |                 |
  Ten specialists   Three blind       Meta-Evaluator
   (independent +      judges          (process only)
   sequential debate)     |
       |                  |
       +---------+--------+
                 |
          Evolving plan
                 |
       SQLite session record
                 |
      Full transcript is queryable
```

### Workspace crates

| Crate | Responsibility | Status |
|---|---|---|
| `polythink-core` | Typed task, plan versions, assessments, bilateral exchanges, blind audits and completion rules | Implemented |
| `polythink-memory` | SQLite session snapshots, recent-session listing and workspace state-path checks | Implemented |
| `polythink-providers` | Async Anthropic Messages and OpenAI-compatible Chat Completions requests | Implemented |
| `polythink-orchestrator` | Bounded concurrency, per-agent timeout/cancellation and roster-order results | Implemented |
| `polythink-runtime` | Agent ID to provider/model routing and batched model calls | Implemented |
| `polythink-workflow` | Lead plan, independent assessments, sequential debate rounds, blind judges and Meta-Evaluator | Implemented preview |
| `polythink-mcp` | Session tools, provider-backed batches and full-workflow tool | Implemented |
| `polythink-cli` | Initialize state, create sessions and inspect saved sessions | Implemented |

## Full task workflow

The MCP tool `polythink_run_full_workflow` executes this sequence:

1. The fixed Lead creates Plan V0 without seeing specialist answers.
2. Ten specialists independently assess the original task without seeing Plan V0 or each other's responses.
3. The Lead compares distinct approaches and creates an improved working plan.
4. For each specialist, one at a time: specialist challenge → Lead response → same-specialist rebuttal → Lead resolution and plan revision.
5. The same ten specialists complete the configured second round when `rounds=2`.
6. Three fresh blind judges independently audit the candidate plan. Each judge receives the task and candidate, not the debate transcript or the other judges' reports.
7. The same Lead resolves material judge findings and writes the final plan.
8. The Meta-Evaluator reviews process quality only. It cannot alter the task decision.
9. The session is marked complete only after all three blind audits and the Meta-Evaluation are saved.

Use `rounds=1` for one complete debate round or `rounds=2` for the normal two-round sequence. Other values are rejected.

### Approximate API call count

A two-round execution makes approximately **97 provider calls**:

- 1 initial Lead plan;
- 10 independent specialist assessments;
- 1 alternative-plan synthesis;
- 80 debate turns (10 specialists × 2 rounds × 4 turns);
- 3 blind judges;
- 1 final Lead synthesis;
- 1 Meta-Evaluator.

Actual cost depends on configured provider/model routes, input context, output length and current provider pricing. The MCP tool requires `cost_authorized: true`; the host must set it only after the user explicitly approves the external API spend. Building or installing PolyThink does not authorize paid provider calls.

## Build and test

Requirements:
- Rust stable; workspace MSRV is Rust 1.85.
- Cargo.
- A supported C toolchain may be required for SQLite's bundled native build on some platforms.

From the repository root:

```bash
rustc --version
cargo --version
cargo fmt --all
cargo test --workspace
cargo clippy --workspace --all-targets -- -D warnings
cargo build --workspace --release
```

GitHub Actions runs these four Rust checks on changes to the Rust workspace. The current CI workflow also runs the existing Python test matrix and history-aware security preflight.

## Provider routing

Copy the example configuration:

```bash
mkdir -p .polythink
cp crates/polythink-runtime/runtime.example.json .polythink/runtime.json
```

Edit the model IDs in `.polythink/runtime.json`. It maps canonical agent IDs such as `lead`, `pt-systems-architect`, and `pt-judge-risk` to a provider and model.

Supported protocol identifiers:
- `anthropic_messages`
- `openai_chat_completions`

Set credentials in the MCP server process environment. Do not put credential values in the JSON file:

```bash
export ANTHROPIC_API_KEY="..."
export OPENAI_API_KEY="..."
cargo run -p polythink-mcp
```

Provider safeguards include environment-variable-only credentials, HTTPS for remote endpoints, unauthenticated HTTP only for localhost, redirect blocking, bounded request and response sizes, bounded timeouts and output-token limits. The provider client does not implement automatic retries or a total monetary budget. Each successful API call is billed by its provider.

The runtime example includes a local Ollama-compatible endpoint. It uses unauthenticated HTTP only when the endpoint is localhost; the local model must support the OpenAI-compatible Chat Completions API.

## CLI

Initialize a workspace:

```bash
cargo run -p polythink-cli -- init --workspace .
```

Create a session:

```bash
cargo run -p polythink-cli -- create-session \
  "Design a reliable AI research system" \
  --criterion "All ten specialist assessments are recorded" \
  --constraint "Do not deploy unapproved changes" \
  --workspace .
```

Inspect a session using its returned ID:

```bash
cargo run -p polythink-cli -- show-session SESSION_ID --workspace .
```

The CLI and MCP server use `.polythink/engine.sqlite3` inside the selected workspace. The local routing file is `.polythink/runtime.json`. Both are ignored by Git because they can contain sensitive task context or local configuration.

## MCP tools

The Rust MCP server exposes:
- `polythink_create_session`
- `polythink_get_session`
- `polythink_set_initial_plan`
- `polythink_add_independent_assessment`
- `polythink_begin_exchange`
- `polythink_record_lead_response`
- `polythink_record_agent_rebuttal`
- `polythink_resolve_exchange`
- `polythink_finish_session`
- `polythink_run_agent_batch`
- `polythink_run_full_workflow`

The API-backed tools require the optional `.polythink/runtime.json` and the referenced environment variables. Both require `cost_authorized: true`. The full workflow checkpoints the session after meaningful state changes and returns a compact result with its `session_id`, plan, phase counts and completion state. Retrieve the complete plan history, specialist transcripts, judge reports and Meta-Evaluation with `polythink_get_session`.

For Codex:

```bash
codex mcp add polythink -- cargo run --manifest-path /absolute/path/to/polythink/Cargo.toml -p polythink-mcp
```

For Claude Code:

```bash
claude mcp add polythink -- cargo run --manifest-path /absolute/path/to/polythink/Cargo.toml -p polythink-mcp
```

For Cursor, Antigravity, Gemini CLI, OpenCode and other MCP hosts, configure a local stdio server with command `cargo` and arguments:

```json
[
  "run",
  "--manifest-path",
  "/absolute/path/to/polythink/Cargo.toml",
  "-p",
  "polythink-mcp"
]
```

Host configuration file locations and wrapper syntax vary; use the host's current MCP documentation. For regular use, build the server once with `cargo build --release -p polythink-mcp` and configure the absolute binary path.

## Current boundaries and next migration work

Remaining boundaries:
- Native host config registration is implemented for seven hosts and covered by unit tests, but live authenticated IDE sessions have not been tested on every host/version.
- Grok Build stays on the existing V14 native skill/subagent adapter because no verified local MCP config format is claimed.
- The Rust task and Evolution workflows use provider APIs; they do not inherit host browser, shell, filesystem or other local tools.
- Automatic provider retries and a hard total monetary budget are not yet implemented.
- Live provider smoke tests are implemented but require user-configured credentials and explicit execution.

The existing V14 Python runtime and platform adapters remain available during this migration. Do not remove them until equivalent Rust behavior has been tested against representative V14 traces, saved-session migration has been validated, provider cost controls have been added, and paired benchmark/regression results justify changing the default runtime.
