# PolyThink with Grok

Choose the path that matches the Grok surface you use.

## Option A — Grok Build (native agents)

Install with:

```bash
python3 install.py --platform grok --scope workspace --root "$PWD"
```

The installer puts the Agents Window skill in `.agents/skills/polythink/` and custom agents in `.cursor/agents/`. It also installs the Terminal UI skill in `.grok/skills/polythink/` and its agents in `.grok/agents/`. Open Grok Build, enable/reload the skill and subagents as required by the current version, then ask its primary agent to use `polythink` and delegate to the `pt-*` profiles.

## Option B — Standard Grok chat / web app (manual separate sessions)

A normal single chat does not prove that ten independent agents ran. For genuine context separation without API orchestration, use separate Grok chats:

1. Open one chat for the Lead. Paste `LEAD-BOOTSTRAP.md` and ask it to own the task and maintain the plan.
2. Open ten separate chats. In each, paste the matching `pt-*.md` role card from `.polythink/agents/`. Give each specialist only the original objective, success criteria, and constraints for its independent first pass.
3. Return each independent assessment to the Lead chat. The Lead creates Plan v0 and compares alternatives.
4. For Agent 1, send the current plan to that same Agent 1 chat. Copy its challenge back to the Lead. Copy the Lead's response to the same Agent 1 chat. Copy its rebuttal back to the Lead. The Lead resolves it and updates the plan. Repeat for Agents 2–10.
5. Repeat the complete exchange for Round 2 using the latest plan and the same specialist chats.
6. Open three new, blank Grok chats for blind judges. Give them only the original task, success criteria, constraints, candidate plan and evidence register. Never share the debate transcript.
7. Return judge reports to the Lead. The Lead produces the final plan. Use a separate chat for process Meta-Evaluation.

This method is independent by chat context, but all delegation and copying between chats is manual. Do not call it automated orchestration.

## Option C — xAI API (automated provider calls)

```bash
export XAI_API_KEY="your-key"
cp .polythink/universal_runtime/models.example.json \
   .polythink/universal_runtime/models.json
```

Edit `models.json` so `lead` and `default_agent` use `provider: "xai"` and an actual model ID. Then run:

```bash
python3 .polythink/universal_runtime/run_universal.py \
  --problem "Your objective" \
  --workspace "$PWD" \
  --config .polythink/universal_runtime/models.json \
  --rounds 2
```

The xAI API is a separate developer product. A Grok app subscription does not automatically provide an `XAI_API_KEY` or API usage credits. API calls are billed under the xAI developer account.
