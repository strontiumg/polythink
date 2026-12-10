# PolyThink with Grok

Choose the path that matches the Grok surface you use.

## Option A — Grok Build (native agents)

Install with:

```bash
python3 install.py --platform grok --scope workspace --root "$PWD"
```

The installer puts the Agents Window skill in `.agents/skills/polythink/` and custom agents in `.cursor/agents/`. It also installs the Terminal UI skill in `.grok/skills/polythink/` and its agents in `.grok/agents/`. Open Grok Build, enable/reload the skill and subagents as required by the current version, then ask its primary agent to use `polythink` and delegate to the `pt-*` profiles.

## Option B — Standard Grok chat / web app (manual separate sessions)

Use the shared [manual chat guide](../manual-chat/README.md) and [Lead bootstrap](../manual-chat/LEAD-BOOTSTRAP.md). The bootstrap is also copied here as `LEAD-BOOTSTRAP.md` for convenience. It defaults to three specialists and explains how to escalate to the full roster.

Separate Grok conversations provide independent contexts, but all delegation and copying is manual. A single chat that simulates several agents is not an automated swarm and must be labeled as a simulation.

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
