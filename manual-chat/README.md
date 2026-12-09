# PolyThink in standard AI chat apps

Use this pack for chat surfaces that do not expose native subagents or Agent Skills execution. Examples may include standard Claude chat, ChatGPT chat, standard Grok chat, Gemini chat, and other conversational interfaces.

This mode uses separate conversation threads as isolated agent contexts. It is manual coordination, not an automated swarm.

## Chat layout

Create and keep these conversations:

- 1 Lead conversation: paste `LEAD-BOOTSTRAP.md` and keep the task's current plan here.
- 10 specialist conversations: paste one matching role profile from `.polythink/agents/` into each conversation.
- 3 blind-judge conversations: start three fresh chats only after the Lead has a candidate plan. Do not share debate logs with them.

## Workflow

1. Give every specialist only the original task, success criteria, and hard constraints for its independent assessment. Do not show Plan v0 yet.
2. Bring all independent assessments to the single Lead conversation. The Lead writes Plan v0 and compares 2–4 alternatives.
3. Work through specialists one at a time. Give the current plan to Agent 1; return its challenge to the Lead; return the Lead's answer to that same Agent 1 conversation; return its rebuttal to the Lead. The Lead resolves the issue and updates the one current plan.
4. Repeat with Agents 2–10, always giving each the latest plan.
5. Complete the second full debate round with the same Lead and the same ten specialist conversations.
6. Give the final candidate and evidence register—but not the debate transcript—to three new blind-judge conversations.
7. Return their reports to the Lead for final synthesis. Use a separate conversation for process Meta-Evaluation if needed.
8. Save the final plan, debate log, evidence ledger, and unresolved disagreements in the workspace.

Do not claim that platform-native independent agents, tool execution, live research, or tests occurred unless those features were actually used. The manual mode is only as verifiable as the source material and actions supplied to the chats.
