# PolyThink V14 — Memory, Evaluation, and Evolution

## Memory layers

- **Episodic:** prior tasks, plans, debate decisions, and observed outcomes.
- **Semantic:** verified facts, definitions, entities, and relationships with sources.
- **Procedural:** approaches, checklists, and tools that worked.
- **Performance:** agent quality by domain and measurable outcomes.
- **Experiment:** hypotheses, methods, results, sample, limitations, and reproducibility.
- **Evolution:** system-level diagnoses, candidate changes, benchmark runs, releases, and rollbacks.

## Memory integrity

Every durable item should carry its source, date, scope, confidence, evidence status, and review/expiry condition. Repeated agent claims do not become facts. Correct, expire, or retire memories when evidence changes. Preserve provenance and distinguish observations from interpretation. Do not store secrets or unnecessary sensitive personal information.

## Agent evaluation

Track by domain and by measurable outcome, not rhetorical confidence. Useful metrics include factual claim accuracy and correction rate; useful high-impact challenges found; evidence quality and source independence; calibration on explicit, resolved probability forecasts; experiment design usefulness; false-positive rate and overlooked critical issues; and outcome quality relative to time/cost. Do not create a single universal agent ranking. A specialist can be strong in one domain and weak in another. Small samples must be labeled inconclusive.

## Controlled system evolution

1. Record process observations after each completed task.
2. Record actual outcomes only when supported by external measurements, user confirmation, or inspectable artifacts. Keep self-reported agent impressions separate.
3. Identify repeated failure patterns and plausible competing causes.
4. Have the Evolution Council propose a small candidate change.
5. Benchmark baseline and candidate on identical core, holdout, and regression cases using the same rubric.
6. Compare quality, critical errors, success rate, cost, and latency.
7. Run offline tests, installer tests, workflow tests, and targeted regression tests.
8. Require independent adversarial review and explicit human approval before promotion.
9. Version every promotion, back up changed files, monitor the result, and roll back if a critical regression appears.

No agent may silently rewrite governing instructions, grant itself tools, change safety/permission rules, modify promotion gates, or approve its own changes. The Evolution Engine changes orchestration and instructions; it does not retrain underlying model weights.

See `references/evolution-engine.md` for the full process and `skill/scripts/` for the local tooling.
