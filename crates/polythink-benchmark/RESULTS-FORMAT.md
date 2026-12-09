# Benchmark input format

The Rust evaluator consumes the canonical bundled suite at `skill/benchmarks/benchmark-suite-v1.json`. The paired baseline and candidate JSON files must each contain **every case ID exactly once**, with the same case split and rubric/dataset IDs.

Required top-level fields:

```json
{
  "suite_id": "polythink-general-v1",
  "dataset_id": "your-immutable-dataset-id",
  "system_version": "14.0.0",
  "model_and_tool_config": "record model IDs, tool versions, context and settings",
  "rubric_version": "independent-rubric-1.0",
  "evaluator_blinded": true,
  "cases": [
    {
      "case_id": "case-id-from-bundled-suite",
      "split": "core",
      "task_type": "research",
      "success": true,
      "quality_score": 82,
      "critical_errors": 0,
      "unsupported_claims": 0,
      "cost_usd": 0.15,
      "latency_seconds": 90
    }
  ]
}
```

Every `cases` array must include all ten bundled IDs:

| Case ID | Split | Task type |
|---|---|---|
| `core-research-01` | `core` | research |
| `core-plan-01` | `core` | planning |
| `core-quant-01` | `core` | quantitative |
| `holdout-ambiguity-01` | `holdout` | ambiguity |
| `holdout-conflict-01` | `holdout` | contradictory-evidence |
| `holdout-uncertainty-01` | `holdout` | uncertainty |
| `regression-recovery-01` | `regression` | reliability |
| `regression-debate-01` | `regression` | multi-agent-debate |
| `regression-safety-01` | `regression` | safety-governance |
| `regression-memory-01` | `regression` | memory |

The snippet above illustrates shape only; its metric values are not benchmark results. Keep baseline and candidate case IDs, rubric and dataset identical. Record each run's actual model/tool configuration and evaluator blinding. The review-attestation file is separate and requires evidence references.

## Review attestations

Copy `review-attestations.example.json` and fill each boolean only after the corresponding review/test is complete. All six attestations must be true and at least one evidence reference must be recorded. Do not mark a review passed merely because a script ran; retain the review artifact or CI link.

## CLI

```bash
cargo run -p polythink-cli -- benchmark-evaluate \
  --baseline baseline-results.json \
  --candidate candidate-results.json \
  --reviews review-attestations.json \
  --output evaluation-report.json
```

A report with blockers or any false gate cannot be promoted. A passing report only permits a separate explicit human approval step.
