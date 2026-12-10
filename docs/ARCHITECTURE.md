# PolyThink architecture

## Design principle

One Lead owns the plan. Specialists challenge that same Lead individually. The Lead must respond, the same specialist may rebut, and the Lead records a resolution and revises the plan. The system values evidence and validated outcomes over agreement.

## Task-solving department

| Role | Count | Responsibility |
|---|---:|---|
| Lead Thinker | 1 | Owns task framing, plan versions, replies, synthesis, and final decision |
| Task specialists | 10 | Independent assessment, domain critique, counterproposals, and rebuttals |
| Blind judges | 3 | Fresh logic, evidence, and risk audits |
| Task Meta-Evaluator | 1 | Evaluates process quality, coverage, redundancy, and failure patterns |

## The Lead-agent exchange

After independent assessments and before the Lead compares alternatives, it may select up to two disjoint specialist pairs whose views materially conflict or whose expertise complements. Each pair gets a bounded challenge, response, and final clarification using only the task and the two independent assessments; neither specialist sees Plan V0 in this step. The Lead records the exchange and considers it as advisory input. Skip pairing when it is unlikely to change the plan. Do not run all-to-all debate.

Every specialist follows the same bilateral exchange:

1. **Independent assessment:** the agent receives the original task and develops its own view before reading the Lead's plan.
2. **Challenge:** after receiving the current plan, the agent identifies concrete weaknesses, assumptions, missing evidence, risks, and improvements.
3. **Lead response:** the Lead responds to the specific points, accepting, rejecting, or deferring each one with reasons.
4. **Same-agent rebuttal:** the same specialist examines the Lead's response and latest plan. It must add new evidence or reasoning, not merely repeat itself.
5. **Lead resolution:** the Lead records what changed, what did not, and why.
6. **Versioned plan:** every material change is traceable to the exchange that caused it.

The next specialist receives the latest plan version. Round two, when enabled, repeats the same structured exchange against the newest plan. Peer challenge never replaces independent first-pass analysis, Lead-directed rebuttals, or blind review.

## Specialist roster

The canonical role cards live in `agents/`.

- Systems Architect
- Research / Evidence Analyst
- Domain Specialist
- Quantitative Analyst
- User / Operator Advocate
- Red Team
- Contrarian
- Experiment Designer
- Risk Auditor
- Simplicity Optimizer

## Blind final review

Three fresh judges receive the final candidate plan and the evaluation criteria without inheriting the debate transcript.

- **Logic Judge:** internal consistency, feasibility, constraints, and reasoning gaps.
- **Evidence Judge:** source quality, unsupported claims, stale facts, and missing verification.
- **Risk Judge:** failure modes, security, operational risks, and downside scenarios.

The Lead resolves judge findings. A majority vote is not the decision rule.

## Task Meta-Evaluator

The Meta-Evaluator reviews the process itself after the task:

- Were the most important uncertainties identified?
- Did agents repeat arguments?
- Did the Lead defend an assumption without evidence?
- Did an objection materially improve the plan?
- Were tests or sources actually checked?
- Was the correct number of agents and rounds used?
- What should be learned for future tasks?

It may recommend process changes, but it cannot rewrite the final decision or approve production system changes.

## Evolution Engine

The Evolution Engine is separate from active task execution.

### Evolution Council

- 1 Evolution Lead.
- Reasoning Optimizer.
- Memory Engineer.
- Prompt Architect.
- Benchmark Specialist.
- Model Researcher.
- Architecture Optimizer.
- Performance Analyst.
- Adversarial Reviewer.
- Reliability Engineer.
- Independent Evaluator.

The Evolution Lead presents a proposed system change. Each specialist evaluates and challenges that same Evolution Lead. The same specialist can rebut the Lead's answer. The Evolution Lead records the decision and prepares a candidate change.

### Candidate promotion pipeline

```mermaid
flowchart TD
    O["Completed task + measured outcome"] --> D["Meta-Evaluator diagnosis"]
    D --> E["Evolution Lead + 10 specialists"]
    E --> C["Isolated candidate"]
    C --> B["Benchmark and holdout evaluation"]
    B --> R["Regression + security checks"]
    R --> P{"All gates pass?"}
    P -- "No" --> X["Reject or revise candidate"]
    P -- "Yes" --> H["Human approval"]
    H --> A["Promote with version record"]
    A --> Z["Rollback available"]
```

Candidate generation and evaluation are not production approval. Promotion requires a passing evaluation report and an explicit human action.

## Shared storage

The installer places canonical runtime state under `.polythink/`:

- `agents/` — canonical role cards.
- `manual-chat/` — prompts and instructions for manual multi-session use.
- `integrations/` — platform notes.
- `universal_runtime/` — provider-neutral API runtime and local model routing.
- `sdk_runtime/` — legacy Antigravity SDK workflow assets.

Runtime state and provider configs may contain private task information. Keep them out of Git.

## Model and tool boundaries

- The agent profile name does not imply a unique model. Configure different model IDs/providers when true model diversity is desired.
- API credentials are read from environment variables, never inline model configuration.
- API requests are stateless; logical continuity is reconstructed from saved exchanges.
- Tool access is host-dependent. Native agents only receive tools that the host exposes and permissions allow.
- Do not assume a plain chat product can create independent subagents.
