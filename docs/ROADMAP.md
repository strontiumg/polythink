# PolyThink roadmap

This is an intent document, not a promise that every item is scheduled or implemented. Priorities may change based on user feedback, host APIs, and benchmark results.

## Current baseline — V14.0.0

- Platform-independent skill and canonical role cards.
- Built-in adapters for Claude Code, Codex, Antigravity, Gemini CLI, GitHub Copilot, OpenCode, Cursor, and Grok Build.
- Skills CLI installation instructions for a wider Agent Skills ecosystem.
- Lead-to-specialist bilateral debate protocol.
- Three blind judges and a task Meta-Evaluator.
- Evolution Council, candidate evaluation, approval gate, and rollback helpers.
- Optional Anthropic and OpenAI-compatible API runtime.
- Offline tests, security preflight, and GitHub Actions.

## Near-term priorities

### V14.x — Adoption and reliability

- Add dedicated native adapters for high-demand hosts such as Cline, Roo Code, Kilo Code, Kiro, Zed, Goose, Amp, Continue, and Windsurf where the host's agent format is documented and stable.
- Add a single installer command for skills-only hosts while preserving the difference between skill loading and real subagent orchestration.
- Improve update and migration UX.
- Add end-to-end smoke tests for the native host adapters that can be tested in CI.
- Add release artifacts, checksums, and signed provenance where practical.
- Publish example task traces with private data removed.

### Future — Better orchestration

- More robust provider retries, cancellation, and per-agent budgets.
- Tool adapters for research, code execution, file access, and MCP with explicit permission boundaries.
- More explicit per-agent model capability and cost routing.
- Better resume semantics and durable checkpoints.
- Benchmark suites by task domain and difficulty.

### Future — Better evaluation

- Holdout benchmark governance and contamination checks.
- Confidence calibration from externally observed outcomes.
- Source-independence checks and evidence lineage.
- Ablation testing to measure whether each agent improves the final result.
- Cost / latency / quality Pareto evaluation.

### Future — Community

- Community-contributed platform adapters.
- Public demo tasks and reproducible traces.
- Installation recipes for more AI IDEs and coding agents.
- A contributor guide for role cards, benchmark cases, and provider adapters.

## How to influence the roadmap

Open a GitHub issue with:

- The host or workflow you want supported.
- Official documentation for its skill/agent format.
- The exact installation path and expected behavior.
- A small reproducible example.
- Whether it supports independent subagents, parallel execution, and persistent sessions.

Start with [feature requests](https://github.com/strontiumg/polythink/issues/new?template=feature_request.yml).
