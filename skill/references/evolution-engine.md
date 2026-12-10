# PolyThink V14 — Evolution Engine

## Purpose

The Evolution Engine improves the *problem-solving system* across completed tasks. It is separate from the task-solving Lead and must not interrupt or mutate an active task. The task Lead remains responsible for the user's current objective. The Evolution Lead controls only a candidate system-improvement investigation; the user retains release approval.

The system is not self-training and does not modify model weights. It improves prompts, agent role boundaries, reasoning procedures, memory retrieval, benchmark design, orchestration configuration, and eligible runtime code through a measured candidate/release process.

## Two operating levels

### Continuous light learning (default after each completed task)
1. Run the task Meta-Evaluation after final decision.
2. Record process observations separately from externally observed task outcomes.
3. Identify potential recurring patterns; mark one-off observations as low confidence.
4. Add only provenance-bearing lessons to memory. Do not convert suggestions or repeated opinions into verified facts.
5. Create an evolution event containing session ID, version, task category, issues, suggested tests, and whether actual outcome data is available.
6. Do not alter production prompts, agents, runtime code, permissions, or safety rules.

### Full Evolution Council (on explicit request, recurring failure, or configured cadence)
1. Freeze a baseline version and benchmark suite.
2. Give the Evolution Lead the measured diagnostics, task outcome records, existing lessons, agent performance by domain, and prior benchmark results.
3. Evolution Lead identifies a root-cause hypothesis and creates one or more small candidate changes.
4. Ten Evolution Council specialists independently inspect the proposal, then challenge the same Evolution Lead one-to-one. Use the same challenge → Lead steelman/reply → same-agent rebuttal → Lead resolution pattern as the task debate.
5. Evolution Lead updates the proposal but cannot deploy it.
6. Create a candidate in a separate directory. Never edit the active package during proposal creation or benchmarking.
7. Run paired baseline/candidate results on identical `core`, `holdout`, and `regression` case IDs using the same evaluation rubric and comparable settings.
8. Run existing unit, workflow, installer, schema, security, and regression tests.
9. The independent evaluator and adversarial reviewer inspect benchmark design, scoring consistency, leakage, confounders, and regressions.
10. Generate an evaluation report. A PASS is only eligibility to request promotion, not automatic deployment.
11. Require explicit user approval and an explicit promotion command. Save a full backup and release receipt.
12. Monitor the release; rollback if a critical regression appears.

## Evolution Council roles

- Evolution Lead: owns one evolving candidate proposal and debates each specialist individually.
- Reasoning Optimizer: decomposition, search strategy, anchoring, stopping, and debate efficiency.
- Memory Engineer: provenance, retrieval, freshness, data quality, privacy, and memory retirement.
- Prompt Architect: prompt clarity, role boundaries, schemas, instruction consistency, and injection resistance.
- Benchmark Specialist: paired tests, holdout validity, scoring, sample sizes, leakage, and statistical limitations.
- Model Researcher: task-specific model quality, diversity, routing, availability, cost, and context behavior.
- Architecture Optimizer: state, orchestration, concurrency, APIs, idempotency, and compatibility.
- Performance Analyst: domain-specific performance, contribution quality, cost, latency, and calibration.
- Adversarial Reviewer: reward hacking, benchmark overfit, unsafe behavior, permission escalation, and failure cases.
- Reliability Engineer: checkpoints, recovery, retries, migration, observability, testing, and rollback.
- Independent Evaluator: alternative root causes, independent assessment, and whether evidence warrants a test.

## Memory model

Store each record with:
- record ID and timestamp;
- source session and exact artifact/source reference;
- task category and scope;
- record type (`observation`, `hypothesis`, `verified_fact`, `lesson`, `forecast`, `outcome`);
- confidence and evidence status;
- observed outcome, if externally measured;
- applicable domains and limitations;
- review or expiry condition;
- supersedes / contradicted-by links where applicable.

Separate these memory stores:
- episodic: completed sessions and decision traces;
- semantic: verified knowledge and source-linked facts;
- procedural: methods and protocols that produced good outcomes;
- agent performance: per-domain quality with sample counts and uncertainty;
- failure: reproducible defects and mitigations;
- benchmark: immutable benchmark versions, result hashes, and evaluator rubrics.

Never store credentials, API keys, passwords, private user data, or secrets in evolution memory. Do not store sensitive personal details. Store only task-relevant minimum information. Permit correction, expiry, and deletion of invalid memories.

## Outcome-based agent measurement

Do not reward an agent for verbosity, confidence, consensus, or the number of objections. Score useful contributions against resolved external outcomes where possible:
- useful issue found and independently confirmed;
- severity and impact of missed issues;
- factual claim accuracy and correction rate;
- source reliability and independence;
- calibration only for explicit, resolved probability forecasts;
- experiment quality and reproducibility;
- cost and latency per verified contribution.

Track performance by task domain, role, model, prompt version, and sample count. Suppress rankings when sample sizes are too small. A performance score is decision support, not a measure of an agent's general intelligence.

## Candidate change requirements

Every candidate must provide:
- precise root-cause hypothesis;
- exact target files and reason for each change;
- expected benefit and intended task domains;
- possible regressions and safety implications;
- testable acceptance criteria;
- core, holdout, and regression benchmark cases;
- matched baseline and candidate results;
- independent scoring method;
- execution cost and latency;
- version and changelog;
- rollback plan.

Prefer the smallest change that can test the hypothesis. Avoid changing multiple unrelated components in one candidate. Never optimize only the visible benchmark suite; preserve a holdout set and rotate or expand cases when leakage is suspected.

## Promotion gates

The bundled evaluator uses paired case IDs and requires all three result splits. Default gates:
- holdout quality improves by at least 1 point; OR quality is no worse than 0.5 points and mean cost improves by at least 5%;
- regression quality is no worse than 1 point;
- no increase in total critical errors;
- overall success rate does not fall by more than 2 percentage points;
- mean cost increase stays within 10%;
- median latency increase stays within 15%.

These are configurable starting thresholds, not universal scientific standards. Adjust only with documented justification. The evaluator reports descriptive deltas and does not claim statistical significance. Require adequate samples, consistent rubrics, and independent evaluation before relying on a PASS.

A candidate that fails a gate is not promoted. The Evolution Council may revise it or discard it. A candidate that passes still requires explicit human approval.

## Immutable governance boundaries

The Evolution Engine must never autonomously:
- weaken or remove safety instructions, policy restrictions, or human approval gates;
- grant new tools, network access, credentials, or filesystem permissions;
- change data-retention or privacy settings;
- run code against production or external services without authorization;
- modify its own evaluation code, promotion gates, or rollback mechanism as part of the candidate;
- declare its own proposal correct without independent benchmark results.

Promotion changes only the reviewed PolyThink package files under `skill/`, `agents/`, and `sdk_runtime/`, after the user inspects the candidate diff, PASS report, and rollback plan and explicitly runs the helper with `--approve`. It is not a system installation: never modify OS services, daemons, startup items, host-agent configuration, permissions, or files outside the package root. The promotion helper excludes installer logic, benchmark/evolution gate scripts, tests, credentials, and safety policy. Any governance change needs a separate human-led review.

## Commands

Initialize the workspace evolution store:

```bash
python3 skill/scripts/init_evolution.py --workspace "/path/to/workspace"
```

Record a measured external outcome using a JSON file:

```bash
python3 skill/scripts/record_outcome.py outcome.json --workspace "/path/to/workspace"
```

Append a provenance-bearing lesson (do not promote an unsupported hypothesis to a fact):

```bash
python3 skill/scripts/record_lesson.py lesson.json --workspace "/path/to/workspace"
```

Append independently measured, domain-specific agent performance evidence:

```bash
python3 skill/scripts/record_agent_performance.py agent-performance.json --workspace "/path/to/workspace"
```

Create and finalize an isolated candidate outside the active package root:

```bash
python3 skill/scripts/create_candidate.py \
  --package-root "/path/to/polythink-v12" \
  --workspace "/path/to/separate-workspace" \
  --proposal-id EV-2026-001 \
  --candidate-version 12.1.0

python3 skill/scripts/finalize_candidate.py \
  --candidate "/path/to/separate-workspace/.polythink/evolution/candidates/12.1.0-EV-2026-001" \
  --changes "/path/to/separate-workspace/.polythink/evolution/candidates/12.1.0-EV-2026-001/changes.json"
```

Run the same benchmark suite and rubric on the baseline and candidate using an Antigravity evaluation harness or another reproducible runner, with independent scoring. The bundled evaluator validates and compares the resulting files; it does not itself launch tasks or score model outputs. Compare paired baseline and candidate results using the finalized candidate manifest and the same non-empty suite ID and rubric version:

```bash
python3 skill/scripts/evaluate_candidate.py \
  --baseline baseline-results.json \
  --candidate candidate-results.json \
  --candidate-manifest candidate/candidate-manifest.json \
  --base-version 14.0.0 \
  --candidate-version 12.1.0 \
  --output candidate/evaluation-report.json
```

Promote only after reviewing a PASS report and candidate manifest:

```bash
python3 skill/scripts/promote_candidate.py \
  --candidate candidate \
  --package-root "/path/to/polythink-v12" \
  --approve
```

Rollback by the release ID printed by promotion:

```bash
python3 skill/scripts/rollback_candidate.py \
  --package-root "/path/to/polythink-v12" \
  --release-id RELEASE_ID
```

## Failure handling

- Missing observed outcome data: record the gap; do not invent outcome quality.
- Missing or non-paired benchmark cases: evaluation is invalid; do not promote.
- Failed workflow/test: mark candidate failed and preserve logs.
- SDK or agent unavailable: mark that council seat as not run, not simulated.
- Promotion interrupted: use release receipt and backups; verify hashes before recovery.
- New release regresses: freeze further promotions and rollback to the last known-good release.
