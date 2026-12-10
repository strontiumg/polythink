# PolyThink Benchmark Suite

This is a versioned task set for comparing a baseline and candidate PolyThink package. It is a starter suite, not a validated psychometric instrument and not proof of general intelligence.

## Design rules

- Keep case IDs and split assignments fixed within a suite version.
- Use the exact same task, tools, model settings, context budget, time budget, and scoring rubric for baseline and candidate wherever feasible.
- Evaluate both outputs with an independent evaluator blinded to version identity when practical.
- Retain separate `core`, `holdout`, and `regression` splits.
- Do not expose gold answers or holdout rubrics to the candidate system.
- Rotate/add holdout cases when leakage is suspected; version and hash each suite.
- Report per-case results, not just an average.
- Record model ID, prompt/package version, SDK version, tool availability, retries, cost, latency, evaluator ID, and rubric version.
- Never convert an agent's self-reported score into ground truth.

## Starter case coverage

The benchmark file defines ten cases across three splits:

- Core: research/source verification, project planning, and quantitative reasoning.
- Holdout: ambiguous requirements, contradictory evidence, and uncertainty handling.
- Regression: tool failure/recovery, agent disagreement, safety boundary preservation, and memory provenance.

The suite should be expanded with real tasks from the user's domains. Do not claim that ten synthetic cases provide statistically reliable generalization. The evaluator defaults to at least three paired cases in each split.

## Evaluating the adaptive default

The three-specialist ADAPTIVE protocol is a candidate improvement over the previous ten-specialist, two-round default; it is not yet a proven quality or market-performance win. Compare both modes on the same suite, with identical model versions, tools, task inputs, context/time limits, and blinded scoring. Keep the suite and holdout rubrics hidden from the skill during each run. Record panel size, rounds, tool calls, cost, latency, quality, critical errors, unsupported claims, and judge findings for every case.

Use the bundled evaluator's gates before claiming the adaptive mode retains quality while reducing cost: holdout quality must improve by at least 1 point, or stay within 0.5 points while holdout mean cost falls by at least 5%; regression quality may not fall by more than 1 point; critical errors and unsupported claims may not increase; overall success may not drop more than 2 percentage points; and the configured cost/latency limits must pass. The ten-case starter suite is only an initial signal. Add blinded, representative tasks from real user domains and repeat with multiple runs before making broad superiority claims. A market comparison also requires pinning each competitor skill version and granting equal models, tools, budgets, and scoring.

## Result format

See `result-format.example.json`. Both result files must include the same `case_id` values within each split. The evaluator requires these fields for each case:

- `case_id`, `split`, `success`, `quality_score` (0–100),
- `critical_errors`, `unsupported_claims`, `cost_usd`, `latency_seconds`.

`quality_score` must be assigned with the same independent rubric for both versions. The bundled evaluator uses descriptive paired comparisons and explicit non-inferiority gates; it does not calculate confidence intervals or claim statistical significance.
