# PolyThink Rust Engine — Preview 0.1.0

## Status

PolyThink has a hybrid Rust implementation alongside its V14 Python runtime, platform adapters, Markdown skill and 25 task/evolution role cards. Rust Preview 0.1.0 is a parallel code line; it does not delete or silently replace the V14 baseline.

Implemented Rust crates:
- `polythink-core`: typed session and plan-version model, ordered same-agent rebuttals, three blind audits and Meta-Evaluator completion rules.
- `polythink-memory`: SQLite persistence and recoverable session snapshots.
- `polythink-providers`: bounded async Anthropic Messages and OpenAI-compatible Chat Completions clients.
- `polythink-orchestrator`: bounded concurrency, timeout/cancellation and roster-order results.
- `polythink-runtime`: agent-ID to provider/model routing.
- `polythink-workflow`: full Lead + ten-specialist task workflow.
- `polythink-benchmark`: paired core/holdout/regression evaluation and release gates.
- `polythink-evolution`: separate Evolution Lead, ten-member Council, isolated proposals, promotion and rollback.
- `polythink-hosts`: project-local Rust MCP bridge installers for eight host formats.
- `polythink-mcp`: persistent session, task workflow and Evolution Council tools.
- `polythink-cli`: local state, host install, benchmark evaluation, promotion and rollback commands.

## Task-solving workflow

The fixed task Lead owns the single evolving plan:

1. Lead creates Plan V0 without seeing specialist answers.
2. Ten specialists independently assess the original task.
3. The Lead may select up to two specialist pairs for bounded peer challenge based on material disagreement or complementary expertise; the pair sees only the task and independent assessments, not Plan V0.
4. Lead compares distinct approaches and creates an improved plan using peer notes as advisory input.
5. Each specialist challenges the same Lead individually; Lead responds; the same specialist rebuts; Lead resolves and revises the plan.
6. The ten specialists complete a second full debate round when `rounds=2`.
7. Three fresh blind judges inspect the candidate independently.
7. The same Lead resolves judge findings and writes the final plan.
8. The process-only Meta-Evaluator reviews the debate, but cannot change the task decision.

The provider-call count varies by selected workflow, configured routes, retries, and optional peer challenges. Do not infer a fixed count from the roster. Use the runtime's recorded provider requests for a run-specific count and cost; model pricing and output length determine spend. The MCP tool requires `cost_authorized: true`, set only after explicit user approval.

## Evolution Council and proposal lifecycle

The separate Evolution Lead (`pt-evolution-lead`) owns system improvements, not the user's task. It uses the original ten V14 Evolution Council roles. Each Council specialist first reviews the same diagnostics and baseline files independently; then each challenges the same Evolution Lead one-to-one, receives the Lead's response, rebuts that response, and gets a Lead resolution.

The final Evolution Lead recommendation is one of:
- `test_candidate`: create an isolated candidate for benchmark testing only.
- `keep_current`: do not create/promote a change.
- `needs_more_evidence`: collect more evidence before changing anything.

Evolution Council call count varies with configured routes, retries, and returned output. Use recorded provider requests for run-specific accounting. The MCP tool `polythink_run_evolution_council` requires `cost_authorized: true` after explicit approval. It also requires:
- a valid `.polythink/runtime.json`;
- configured provider credentials in the MCP process environment;
- explicit `target_paths` selected from the Evolution allowlist.

Protected files include the governing skill, Evolution policy, benchmark/promotion scripts, CI workflows and protected governance roles. Proposals and candidate copies are saved under `.polythink/evolution/`; proposal generation never writes to active production files.

Retrieve a proposal with `polythink_evolution_get_proposal`. The full council discussion and candidate files are saved locally in the Evolution store.

## Paired benchmarks and promotion gates

The Rust evaluator uses the canonical `skill/benchmarks/benchmark-suite-v1.json`. Baseline and candidate results must contain all ten case IDs exactly once, in the original `core`, `holdout` and `regression` splits. The evaluator calculates quality, success, critical errors, unsupported claims, mean cost and median latency.

Default V14 acceptance rules:
- Holdout quality improves by at least 1 point, OR quality is no worse than -0.5 points and mean cost improves by at least 5%.
- Regression quality drop is no worse than 1 point.
- No increase in critical errors.
- Overall success-rate drop is no more than 2 percentage points.
- Mean cost increase is no more than 10%.
- Median latency increase is no more than 15%.
- Paired-configuration, blinded-holdout, tests, security, independent-evaluator and adversarial-review attestations all pass, with evidence references.

The input fields and exact case IDs are documented in `crates/polythink-benchmark/RESULTS-FORMAT.md`. The attestation template is `crates/polythink-benchmark/review-attestations.example.json`; all booleans default to `false` deliberately.

A PASS means only “eligible to request human approval”. It is not statistical significance and never promotes automatically.

Evaluate paired results:

```bash
cargo run -p polythink-cli -- benchmark-evaluate \
  --baseline .polythink/evolution/runs/baseline.json \
  --candidate .polythink/evolution/runs/candidate.json \
  --reviews .polythink/evolution/runs/review-attestations.json \
  --output .polythink/evolution/runs/evaluation-report.json
```

Promote only after a passing report and explicit human approval:

```bash
cargo run -p polythink-cli -- promote-candidate EV-PROPOSAL-ID \
  --evaluation-report .polythink/evolution/runs/evaluation-report.json \
  --workspace . --approve
```

The promotion command checks the proposal recommendation, complete all-true gate map, empty blockers, exact baseline/candidate versions, candidate-manifest integrity, baseline SHA-256 values and candidate SHA-256 values. It creates a backup and release receipt. Rollback is available only while promoted files still match the receipt:

```bash
cargo run -p polythink-cli -- rollback REL-RELEASE-ID --workspace .
```

## Native IDE bridges

`polythink-hosts` merges the Rust MCP server into project-level configuration and preserves existing unrelated MCP entries.

| Host | Project configuration | Bridge status |
|---|---|---|
| Claude Code | `.mcp.json` | Installer implemented |
| Codex | `.codex/config.toml` | Installer implemented |
| Antigravity | `.agents/mcp_config.json` | Installer implemented |
| Cursor | `.cursor/mcp.json` | Installer implemented |
| Gemini CLI | `.gemini/settings.json` | Installer implemented |
| GitHub Copilot | `.mcp.json` (portable Copilot harness) | Installer implemented |
| OpenCode | `opencode.json` | Installer implemented |
| Grok Build | `.cursor/mcp.json` | Installer implemented; Agents Window and Terminal UI read the Cursor-compatible MCP config |

Use:

```bash
cargo run -p polythink-cli -- host-list
cargo run -p polythink-cli -- host-install cursor \
  --workspace "/absolute/path/to/target-project" \
  --polythink-repo "/absolute/path/to/polythink"

cargo run -p polythink-cli -- host-install codex \
  --workspace "/absolute/path/to/target-project" \
  --polythink-repo "/absolute/path/to/polythink"
```

These commands write configuration into the target project (which can be Python, JavaScript, etc.) while the MCP command points back to the separate PolyThink Rust source checkout. The bridge sets `POLYTHINK_WORKSPACE` to the target project so the MCP server opens that project's SQLite state and provider-routing file. These commands register the Rust MCP server only. Use the existing `python3 install.py` V14 installer to place the skill and canonical native role-card files in the target host's agent directory.

The config writers have unit tests for supported JSON/TOML formats and config preservation. Those tests do not prove that every installed host version launches successfully; live IDE session verification remains an operational check.

## Live authenticated provider testing

Ignored live smoke tests exist for OpenAI and Anthropic at `crates/polythink-providers/tests/live_smoke.rs`. Ordinary CI compiles them but does not run them. Each makes one minimal paid request (32 output tokens, 45-second timeout).

For local instructions see `crates/polythink-providers/LIVE-TESTING.md`. The manual GitHub workflow is `.github/workflows/live-provider-smoke.yml`. Configure the GitHub environment `live-provider-tests` with the selected provider's secret, enter a valid model ID and type `YES`. Do not put API keys in source, config JSON or chat.

No live authenticated result is claimed until a user deliberately triggers one of these paid tests with a valid key. A successful smoke test confirms connectivity and basic response parsing for that model at that time; it does not establish full multi-agent task quality.

## Build and validate

Requirements:
- Rust stable; workspace MSRV Rust 1.85.
- Cargo.
- A supported C toolchain may be required for bundled SQLite on some platforms.

The repository includes `Cargo.lock`. Run:

```bash
rustc --version
cargo --version
cargo fmt --all -- --check
cargo test --workspace --locked
cargo clippy --workspace --all-targets --locked -- -D warnings
cargo build --workspace --release --locked
```

GitHub Rust CI performs these checks and keeps `Cargo.lock` synchronized. The read-only build/test job is separate from the small lockfile-commit job.

## Provider routing

Copy the example configuration:

```bash
mkdir -p .polythink
cp crates/polythink-runtime/runtime.example.json .polythink/runtime.json
```

Edit model IDs and keep API-key values in the MCP process environment only:

```bash
export ANTHROPIC_API_KEY="..."
export OPENAI_API_KEY="..."
cargo run -p polythink-mcp
```

The routing file includes task roles (Lead, ten specialists, three blind judges, Meta-Evaluator) and Evolution roles (Evolution Lead plus ten Council members). Supported protocols are `anthropic_messages` and `openai_chat_completions`; the sample also includes an unauthenticated localhost-only OpenAI-compatible Ollama endpoint.

Provider safeguards include environment-variable-only credentials, HTTPS for remote endpoints, localhost-only unauthenticated HTTP, redirect blocking, bounded request/response sizes, timeouts and output-token limits. Automatic retries and a hard total monetary budget are not yet implemented. Each successful provider call is billed by that provider.

## CLI quick reference

```bash
cargo run -p polythink-cli -- init --workspace .
cargo run -p polythink-cli -- evolution-init --workspace .
cargo run -p polythink-cli -- evolution-show EV-PROPOSAL-ID --workspace .
cargo run -p polythink-cli -- host-list
cargo run -p polythink-cli -- host-install antigravity --workspace .
```

## MCP tools

Task/session tools:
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

Evolution tools:
- `polythink_run_evolution_council`
- `polythink_evolution_get_proposal`

Both task and Evolution provider-backed workflow tools require a configured routing file and `cost_authorized: true`. Full transcripts, plan history, council logs and candidate files are persisted locally.

## Boundaries that remain

- Live authenticated provider verification requires user-supplied provider secrets and an explicitly authorized paid test.
- End-to-end MCP session validation on every installed host/version remains a manual integration check.
- Grok Build stays on the existing native V14 adapter until its supported MCP file format is documented and validated.
- Rust workflows do not inherit host browser, shell, filesystem or other local tools.
- Automatic retries and hard total-spend limits are not yet implemented.
- Paired V14-versus-Rust quality/cost/latency evaluation is still required before making Rust the default runtime.

Keep V14 intact until paired task traces, session migration and operational host validation justify switching the default.
