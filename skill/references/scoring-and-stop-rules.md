# PolyThink V14 — Plan Scoring and Stop Rules

Use scoring as decision support, not as a truth detector or an automatic vote.

## Default criteria

| Criterion | Default weight |
|---|---:|
| Goal fit | 0.25 |
| Evidence quality | 0.20 |
| Feasibility | 0.15 |
| Risk control | 0.15 |
| Cost/time efficiency | 0.10 |
| Robustness | 0.10 |
| Simplicity | 0.05 |

Adjust weights only with an explicit reason. Compare every option against the same criteria. If the evidence does not support a numeric score, use high / medium / low / unknown with a short basis rather than inventing precision. Record hard constraints separately; an option that violates a hard constraint is not rescued by a high weighted score.

## Risk priority

For each material risk, record likelihood, impact, detectability, time-to-harm, reversibility, owner, trigger, mitigation, residual exposure, and stop condition. Avoid false numeric precision when data is absent.

## Plan status

- `GO`: critical validation gates passed; no unaddressed critical blocker remains.
- `CONDITIONAL`: feasible only after named evidence, approvals, experiments, or mitigations.
- `NO-GO`: a hard constraint, critical blocker, or unacceptable residual risk makes the plan unsuitable.

## Stop conditions

Stop when:
- all planned agent exchanges have been completed or omissions are explicit;
- the three fresh blind audits have been run or missing audits are disclosed;
- high-severity objections are addressed, independently falsified, or mitigated and marked unresolved;
- material claims have evidence statuses;
- experiments are marked proposed/not run/executed/passed/failed/inconclusive accurately;
- no critical contradiction is hidden;
- another round is unlikely to materially improve the decision relative to its cost.

Never stop only because agents agree, the score stops changing, or the Lead is tired of debate. When evidence is unavailable, return a conditional plan with the most decision-relevant next test.
