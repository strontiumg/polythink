# PolyThink paired evaluation

This protocol compares three arms on the same tasks:

1. **Baseline:** a strong single agent with no added critique scaffold.
2. **Structured critique:** the same agent with a fixed self-critique prompt.
3. **PolyThink FOCUS:** the skill and supported independent agents.

No comparative result is established until paired runs are complete and independently scored. The existing ten-case suite is a starter set, not a validated instrument or proof of superiority.

## Controls

- Keep task input, model/version, tools, context, and time limits identical across arms wherever feasible. Record unavoidable differences.
- Randomize arm order. Replace arm names with random labels before scoring.
- Before any arm starts, commit a registration file with exact prompts, per-case success criteria and critical errors, the rubric, arm-order method, model/tool versions, budgets, thresholds, and exclusions. Record that commit SHA in every result. Do not alter the registration after outputs exist; amendments require a new version, and affected cases are excluded from confirmatory results.
- Freeze the rubric, thresholds, suite version, and exclusions before the runs. Keep holdout cases and scoring keys hidden from all systems.
- Score with an independent reviewer who did not produce the answers. PolyThink's own judges cannot be the sole evaluator.
- Save exact prompts, outputs, agent steps, tool calls, failures, retries, elapsed time, tokens, and provider-reported cost.
- Include every attempted case, including failures and exclusions with reasons. Publish wins and failures together.
- Use `null` for unavailable cost/token measurements; never infer them from agent counts or prose.

## Scoring

Before running, define task-specific gold criteria and critical-error conditions. Score each anonymized output on five 0–4 dimensions: goal completion, correctness/evidence, coverage of material risks, actionability, and clarity. Also count missed critical issues and unsupported claims. Preserve dimension scores and notes rather than reporting only a total.

Report paired per-task outcomes, success rate, median and range for quality, elapsed time, tokens and cost, critical errors, unsupported claims, and failure count. Show all raw task results. Do not infer general performance or statistical significance from the ten starter cases.

## Minimum useful study

First run at least three tasks per split as an operational smoke evaluation. Then expand to at least 30 representative tasks across the intended domains, repeat each arm when practical, and pin all model, prompt, tool, and skill versions before making general claims. Numeric non-inferiority margins, budgets, and escalation rules must be set before unblinding; do not tune thresholds after seeing outcomes.

A candidate merits further study only if it meets the predeclared quality margin, adds no critical errors or unsupported claims, and shows a measurable quality, cost, or latency benefit. This is a decision gate for additional study, not a claim of statistical proof. Market comparisons also require pinned competitor versions and equal tools, budgets, and scoring.

## Current status

The repository now contains one independently blind-scored, three-arm pilot on a single hypothetical website-planning task: [pilot report](../../docs/PAIRED-EVAL-PILOT.md). The revised PolyThink plan scored 20/20 across three reviewers, compared with 18.33/20 for direct reasoning and 19/20 for structured self-critique. This is a descriptive result from one task, not a representative evaluation or evidence of statistical significance or general superiority. The report discloses a caught unverified-license assumption, the correction, approximate session duration, and unavailable cost/token metrics. Do not present this as product-performance proof. Continue with the study plan below, preserve all cases including failures, and use `null` for unavailable cost/token metrics.

A ten-case, all-split smoke evaluation is preregistered in [`registrations/smoke-v1-2026-12-13.json`](registrations/smoke-v1-2026-12-13.json). It has not been run; its exact prompts, criteria, exclusions, arm order, and decision thresholds were committed first. The separate HTTP-cache rehearsal below remains excluded.

A separate HTTP-cache research rehearsal is [logged here](../../docs/PAIRED-EVAL-REHEARSAL.md). It is excluded from comparative evidence because its scoring key was written after the answers were generated. This was a process failure; the registration control above is intended to prevent a repeat.

## Existing suite

`benchmark-suite-v1.json` contains ten starter cases split across core, holdout, and regression. `result-format.example.json` shows the current per-system result format. Keep case IDs identical across arms and preserve separate files for each system.
