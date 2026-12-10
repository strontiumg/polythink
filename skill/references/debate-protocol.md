# PolyThink V14 — Debate Protocol

## Fixed roles

The root agent remains the one Lead Thinker. Ten core agents maintain specialist identities. They first assess independently, then selected specialists may conduct a bounded peer challenge before sequentially debating the Lead. Three fresh judges are invoked only after the candidate plan and evidence registers are prepared.

## Bounded specialist cross-challenge

After independent assessments and before Lead-versus-specialist debate, the Lead may select up to two pairs of specialists whose independent conclusions materially conflict or whose expertise is complementary. This step is optional in SPRINT and may be omitted when no useful pairing exists. Do not run an all-to-all debate.

Each selected pair receives the original task, constraints, success criteria, and the two assessments only. One specialist challenges; the other responds; the first gives one final clarification. They identify a specific disagreement, strongest reasoning or evidence, what would change their view, and any remaining uncertainty. They do not see the Lead's baseline plan during this step. The Lead records the exchange, then uses it alongside all independent assessments to revise the working plan before the existing sequential Lead debate.

Peer discussion is advisory: it does not replace either specialist's independent assessment, the specialist's later one-to-one rebuttal with the Lead, or the three blind judges. Record when no pairing was chosen and why. Cap the step at three agent calls per pair; escalate only if a material unresolved disagreement justifies the added cost.

## Required bilateral exchange

Every participating core specialist completes all five stages before the next specialist is activated:

1. **Challenge:** Name the exact plan element, strongest objection, evidence/reasoning, proposed better alternative, trade-offs, falsifier, and 0..1 subjective confidence.
2. **Lead response:** Steelman the objection first. Answer every material point. Disposition each point as ACCEPT / REJECT / PARTIALLY ACCEPT / DEFER with reasons. Return the complete plan.
3. **Same-agent rebuttal:** The same specialist examines the Lead's response and revised plan. It must say what is now resolved, what remains, and whether the Lead created a regression.
4. **Lead resolution:** The Lead answers the rebuttal, decides what changes, and returns the next complete plan version.
5. **Checkpoint:** Save the full exchange, current plan, round number, agent ID, and unresolved items before proceeding.

The next agent always sees the latest plan and relevant decision history. Keep one current plan. Version only material changes.

## Round 2 is a complete debate round

Each participating agent revisits the latest plan with its previous concerns and the resolution history. It then repeats the complete five-stage exchange. Do not reduce Round 2 to a single request for approval. Round 3 requires an explicit high-impact justification. The Lead records the selected panel and why each specialist was activated; the full ten-agent roster is reserved for COUNCIL/DEEP DIVE or escalation.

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
