# PolyThink V14 — Antigravity SDK Runtime

## Purpose

`sdk_runtime/run_polythink.py` is an optional Antigravity-specific runtime. It runs the full ten-specialist workflow with the Google Antigravity Python SDK; it does not implement the portable skill's FOCUS selection. The CLI defaults to two rounds (or the `--rounds` value), so its cost and latency profile differs from DIRECT, FOCUS, or SPRINT. Check actual provider records for each run; do not infer fixed cost from the roster. Install the portable skill alone if you only need the host-neutral protocol.

## Runtime sequence

1. One Lead creates Plan v0.
2. Ten specialists independently think without seeing Plan v0.
3. Each specialist completes a one-to-one challenge / Lead response / same-agent rebuttal / Lead resolution cycle.
4. The same ten specialists complete a full second debate round against the latest plan.
5. The Lead creates claim and experiment registers.
6. Three fresh judge agents audit the candidate without debate history.
7. The same Lead resolves the findings and produces the final plan.

## Checkpoints and resume

The workflow writes `checkpoint.json` after baseline creation, independent thinking, and every completed specialist exchange. It includes the current plan, records, completed agent IDs by round, evidence/experiment registers, and blind audit results.

Resume:

```bash
python3 run_polythink.py --resume "/path/to/session" --workspace "/path/to/workspace"
```

A resumed workflow creates new runtime handles and hydrates them using saved records. This is **reconstructed continuity**, not exact restoration of prior hidden conversations. The in-progress specialist exchange at the point of a crash may be repeated if it was not fully checkpointed.

Checkpoint writes depend on the root workflow having `write_file` capability and the active safety policy allowing it. If unavailable, the workflow warns and continues without disk recovery.

## Model routing

`--model-map` maps custom subagent names to model IDs supported by the parent agent's configured endpoint. According to the SDK docs, `SubagentConfig.model` overrides the model within the parent's configured endpoint and credentials; it is not a cross-provider routing mechanism. Different provider families require a separate routing/orchestration service.

## Tool permissions

Specialists default to read-only capabilities. The Research & Evidence Analyst is granted file viewing and web search in the SDK runner. Blind judges have no tools: they audit only the candidate pack supplied to them. Experiment agents design tests; executing consequential, destructive, financial, or external actions requires explicit user approval and appropriate tool permissions.

## SDK caveat

Antigravity workflow APIs are beta/preview and may change. Install the current SDK and confirm the current documentation before production use. Offline tests validate local package logic with a mocked runtime; they do not prove authentication, model availability, tool permissions, or a successful live Antigravity workflow.
