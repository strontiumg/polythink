# PolyThink in standard AI chat apps

Use this pack when a chat surface cannot launch native subagents or load Agent Skills. It coordinates separate conversations manually; labeling sections as agents in one chat does not create independent agents.

Use ADAPTIVE by default: one Lead and three complementary specialists, followed by three fresh blind judges, final Lead synthesis, and a process-only Meta-Evaluation. For ordinary uncertainty, add only the needed specialists, up to two. Use ten specialists and a second full round only when the user asks for FULL V14, a defined high-stakes trigger applies, a critical blocker appears, or material issues remain unresolved after five specialists.

## Chat layout

- 1 Lead conversation: paste `LEAD-BOOTSTRAP.md` and keep the current plan here.
- 3 specialist conversations for ADAPTIVE: choose complementary roles from `.polythink/agents/`.
- Up to 10 specialist conversations for FULL V14 escalation.
- 3 blind-judge conversations: start fresh chats only after the candidate and evidence register are ready. Do not share debate logs.

## Workflow

1. Define the task, success criteria, constraints, risk, and budget. The Lead writes Plan v0 before reading specialist output.
2. Give each selected specialist only the original task and constraints for independent thinking. Do not show Plan v0 or other specialists' answers.
3. Compare alternatives, then complete one Lead-challenge-response-rebuttal-resolution cycle per specialist, passing the latest plan version each time.
4. Add a full second round only for a material plan change, a high-impact unresolved objection, or a regression. Any material candidate change after blind review requires fresh judges for the revised candidate.
5. Give the candidate and evidence register—but not the debate transcript—to three new blind judges. The Lead resolves their findings, writes the final synthesis, then runs a process-only Meta-Evaluation that cannot change the decision.
6. If the user asks to review the plan before work, wait for feedback. Record each comment, disposition, and reviewed version in `plan-review.md`.
7. Save the plan, debate log, evidence ledger, owner-review notes, and unresolved disagreements when workspace access permits.

## ChatGPT and Codex handoff

When planning in a chat app and implementing in Codex, keep responsibilities explicit. ChatGPT can frame and review the plan; Codex owns repository inspection, edits, commands, and test execution. This is a manual handoff unless a real connector is installed. Before consequential, destructive, or external actions, obtain explicit user approval for the exact scope; silence or `PLAN_READY` is not authorization.

Transfer a compact packet with the task, plan version approved for the exact authorized scope, authorized files/actions, constraints, and stop conditions. After execution, return the actual changed files, diff summary, commands and results, failures, and unresolved issues. When workspace artifacts are available, save the handoff stage, approval reference, and execution evidence with the session record and reconcile them against checkpoint and plan history after a resume. Otherwise keep the handoff state in chat and disclose that no persistent record was saved. If the original conversation or evidence is missing, mark continuity as reconstructed. Review that evidence before marking the task done. Do not paste credentials or claim the chat inspected a file or diff it did not receive or access.

Do not claim native agent execution, tool use, live research, or tests unless those features actually ran. Manual results are only as verifiable as the sources and execution evidence provided to the conversations.
