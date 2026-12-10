# PolyThink V14 — Debate Protocol

## Fixed roles

The root agent remains the one Lead Thinker. Ten core agents maintain specialist identities. They debate the Lead individually and sequentially. No agent-to-agent debate is assumed. Three fresh judges are invoked only after the candidate plan and evidence registers are prepared.

## Required bilateral exchange

Every participating core specialist completes all five stages before the next specialist is activated:

1. **Challenge:** Name the exact plan element, strongest objection, evidence/reasoning, proposed better alternative, trade-offs, falsifier, and 0..1 subjective confidence.
2. **Lead response:** Steelman the objection first. Answer every material point. Disposition each point as ACCEPT / REJECT / PARTIALLY ACCEPT / DEFER with reasons. Return the complete plan.
3. **Same-agent rebuttal:** The same specialist examines the Lead's response and revised plan. It must say what is now resolved, what remains, and whether the Lead created a regression.
4. **Lead resolution:** The Lead answers the rebuttal, decides what changes, and returns the next complete plan version.
5. **Checkpoint:** Save the full exchange, current plan, round number, agent ID, and unresolved items before proceeding.

The next agent always sees the latest plan and relevant decision history. Keep one current plan. Version only material changes.

## Round 2 is a complete debate round

Each participating agent revisits the latest plan with its previous concerns and the resolution history. It then repeats the complete five-stage exchange. Do not reduce Round 2 to a single request for approval. Round 3 requires an explicit high-impact justification. The Lead records the selected panel and why each specialist was activated; the full ten-agent roster is reserved for FULL V14/DEEP or escalation.

## Argument quality test

An objection is actionable only when it identifies:
- what exact claim/step/assumption is weak;
- why it is weak;
- what evidence or reasoning supports the objection;
- what improvement is proposed;
- what new trade-off the improvement creates;
- what observation would prove the objection wrong.

The Lead should distinguish factual disagreement, value trade-offs, and preference. Research or experiments should resolve empirical disagreements where possible. Preserve value disagreements as explicit choices.

## No forced consensus

An agent can remain unconvinced after the Lead responds. The Lead may reject an objection, but must explain why. A single strong objection can block a plan even if all other agents support it.

## Blind final judges

Judge Alpha, Beta, and Gamma are separate fresh agent contexts. They must not see debate logs, original agent opinions, or the Lead's rationale. Their input is restricted to the task, success criteria, hard constraints, candidate plan, evidence register, and experiment register. They return findings; they do not vote.

## Checkpoint and resume integrity

Write a checkpoint after every complete agent exchange. Record `round`, `agent_id`, `challenge`, `lead_reply`, `agent_rebuttal`, `lead_resolution`, current plan, and completed IDs. On process restart, use the checkpoint to reconstruct context and explicitly label reconstructed continuity. Never claim the original hidden agent conversation was restored.
