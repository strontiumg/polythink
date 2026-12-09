# PolyThink Rust Engine — Preview 0.1.0

## Status

The Rust workspace is an experimental parallel implementation. PolyThink V14's Markdown skill, role cards, Python installer, universal API runtime, and platform adapters remain the supported baseline while the Rust engine is validated.

The first Rust preview implements the typed domain model, enforced Lead-agent exchange state machine, SQLite session persistence, CLI scaffolding, and an MCP stdio server for recording and retrieving session state.

It does **not yet** replace the V14 end-to-end runtime or autonomously launch the ten agents. The new provider crate can make bounded async calls to Anthropic Messages and OpenAI-compatible Chat Completions endpoints, and the scheduler can run independent async agent tasks with a concurrency ceiling and per-agent timeouts. Those primitives are not yet joined into a complete Lead-plus-ten-agent runtime. The MCP server exposes structured tools for persisting and validating the workflow; the connected host still supplies the actual agent reasoning.

## Architecture

```text
PolyThink skill + 25 Markdown role cards
                  |
           Host AI / IDE agent
                  |
            MCP stdio server
                  |
          Typed Rust domain core
             /           \
        SQLite memory   CLI
               |
       Provider clients
      /              \
 Anthropic       OpenAI-compatible
      \              /
       Bounded scheduler
```

### Workspace crates

| Crate | Responsibility | Preview status |
|---|---|---|
| `polythink-core` | Task, plan, assessment and exchange types; legal state transitions | Implemented |
| `polythink-memory` | Local SQLite persistence and workspace path checks | Implemented |
| `polythink-mcp` | MCP tools for sessions, debate state, and optional provider-backed agent batches | Implemented; CI validation required |
| `polythink-cli` | Initialize state, create sessions, inspect sessions | Implemented |
| `polythink-providers` | Async Anthropic Messages and OpenAI-compatible Chat Completions clients with credential/transport limits | Implemented preview |
| `polythink-orchestrator` | Bounded concurrency, timeouts, cancellation, stable roster-order results | Implemented preview |
| `polythink-runtime` | Role ID → provider/model routing and batched model calls | Implemented preview; not the full task loop |
| Native host bridges | IDE-specific subagent launch and session continuation | Planned; existing adapters remain |
| Evolution runtime | Benchmark execution, candidate management and promotion | Planned; Python remains baseline |

## Build requirements

- Rust stable; workspace MSRV is Rust 1.85.
- Cargo.
- A C toolchain may be required by SQLite's bundled native build on some platforms.

Install Rust using [rustup](https://rustup.rs/), then from the repository root:

```bash
rustc --version
cargo --version
cargo fmt --all
cargo test --workspace
cargo clippy --workspace --all-targets -- -D warnings
cargo build --workspace --release
```

The workspace currently uses Tokio 1.54.1, the official MCP Rust SDK `rmcp` 3.12.1, and rusqlite 0.43.0. See [Tokio](https://docs.rs/tokio/latest/tokio/), [rmcp](https://docs.rs/rmcp/latest/rmcp/), and [rusqlite](https://docs.rs/rusqlite/latest/rusqlite/).

## CLI

Initialize a workspace:

```bash
cargo run -p polythink-cli -- init --workspace .
```

Create a session:

```bash
cargo run -p polythink-cli -- create-session \
  "Design a reliable AI research system" \
  --criterion "All ten specialist exchanges are recorded" \
  --constraint "Do not deploy unapproved changes" \
  --workspace .
```

Inspect a session by its returned ID:

```bash
cargo run -p polythink-cli -- show-session SESSION_ID --workspace .
```

State is stored in `.polythink/engine.sqlite3`. It contains task and debate content; keep it out of Git.

## Async provider clients and role routing

The `polythink-providers` crate supports:
- Anthropic Messages (`anthropic_messages`).
- OpenAI-compatible Chat Completions (`openai_chat_completions`).
- Environment-variable credentials only.
- HTTPS for remote providers; unauthenticated HTTP is limited to localhost.
- Redirect blocking, bounded request/response sizes, finite timeouts, and output-token limits.

Example provider configs are in `crates/polythink-providers/examples/`. The `polythink-runtime` crate maps an agent ID to a provider ID and model ID, then submits the task through `polythink-orchestrator`. See `crates/polythink-runtime/runtime.example.json`.

The scheduler caps simultaneous calls, applies a per-agent timeout, cancels timed-out futures, and returns outcomes in original roster order. A timeout or provider error is recorded as a per-agent failure; the caller decides whether to retry or continue.

This is not yet an autonomous task runner. The caller supplies each agent's system prompt and task prompt. The complete Lead/debate/judge/evolution loop remains in the V14 skill and native platform integrations until the Rust workflow reaches parity.

## MCP server

Build and run the stdio server:

```bash
cargo run -p polythink-mcp
```

The server uses the current working directory as its workspace and stores state in `.polythink/engine.sqlite3`.

### Exposed tools

- `polythink_create_session`
- `polythink_get_session`
- `polythink_set_initial_plan`
- `polythink_add_independent_assessment`
- `polythink_begin_exchange`
- `polythink_record_lead_response`
- `polythink_record_agent_rebuttal`
- `polythink_resolve_exchange`
- `polythink_finish_session`
- `polythink_run_agent_batch` (requires optional `.polythink/runtime.json` provider routing)
- `polythink_run_full_workflow` (runs the complete Lead + ten specialists + three blind judges + Meta-Evaluator sequence)

The state machine rejects out-of-order transitions, enforces the original agent identity on rebuttals, and allows only one unresolved exchange at a time. The optional batch tool performs provider API calls for the explicit tasks the host submits. The host still owns the Lead's plan, debate sequence, agent prompt construction, tool permissions, and final synthesis.

The MCP server also exposes `polythink_run_agent_batch`. It is available when `.polythink/runtime.json` exists and validates successfully. Each task's `agent_id` selects the role's provider/model route. The MCP tool calls providers through `polythink-runtime` and returns per-agent completion, failure, or timeout records. The root Cargo workspace and MCP crate must include the `polythink-runtime` and `polythink-orchestrator` path dependencies respectively.

Create a local runtime config by copying `crates/polythink-runtime/runtime.example.json` to `.polythink/runtime.json`. Set the referenced provider API keys in the MCP process environment; never put key values in JSON. Restart the MCP server after changing this file.

Example environment setup before launching the MCP server:

```bash
export ANTHROPIC_API_KEY="..."
export OPENAI_API_KEY="..."
cargo run -p polythink-mcp
```

Use `polythink_run_agent_batch` for independent assessments or a single agent's challenge/rebuttal call. Use `polythink_run_full_workflow` to run the complete Lead → ten specialists → two rounds of individual debate → three blind judges → final Lead synthesis → Meta-Evaluator sequence. A two-round workflow makes approximately 97 model calls; actual spend depends on the selected models, token usage, and provider pricing. Both tools require `cost_authorized: true`, which must be supplied only after explicit user approval. The host still owns the Lead's plan, debate order, and final synthesis. API requests are separately billed by each provider. Do not call this tool unless the user has authorized provider usage and cost.

## MCP client setup

For a local clone, use an absolute path to the repository.

### Claude Code

```bash
claude mcp add polythink -- cargo run --manifest-path /absolute/path/to/polythink/Cargo.toml -p polythink-mcp
```

### Codex

```bash
codex mcp add polythink -- cargo run --manifest-path /absolute/path/to/polythink/Cargo.toml -p polythink-mcp
```

### Cursor, Antigravity, OpenCode, Gemini CLI, and other MCP clients

Add a local stdio MCP server to the host's MCP configuration:

```json
{
  "mcpServers": {
    "polythink": {
      "command": "cargo",
      "args": [
        "run",
        "--manifest-path",
        "/absolute/path/to/polythink/Cargo.toml",
        "-p",
        "polythink-mcp"
      ]
    }
  }
}
```

MCP configuration key names vary by host; consult that host's current documentation. For routine use, build once with `cargo build --release -p polythink-mcp` and configure the absolute binary path instead of running Cargo on each launch.

## Migration strategy

1. Keep V14 skill and all native role profiles intact.
2. Validate the Rust state machine against V14 debate traces.
3. Validate SQLite recovery and session migration.
4. Implement async provider adapters and bounded orchestration.
5. Port benchmark and evolution components.
6. Compare identical tasks against V14 Python runtime.
7. Promote Rust only after functional parity and measured reliability targets.

Do not delete the Python runtime during this transition.
