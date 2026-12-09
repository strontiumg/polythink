# Grok and xAI adapter

This package distinguishes three Grok surfaces:

## Grok Build — native skill and subagents

The installer places the Agents Window skill under `.agents/skills/polythink/` and its subagents under `.cursor/agents/`. For the Terminal UI, it also installs the skill under `.grok/skills/polythink/` and subagents under `.grok/agents/`. Use the primary Grok Build agent with the `polythink` skill and delegate to the `pt-*` roles. Exact availability depends on the Grok Build surface and version.

## Standard Grok chat — manual independent sessions

Use the manual separate-chat workflow in `grok/README.md` and `grok/LEAD-BOOTSTRAP.md`. Keep one chat for the Lead, ten separate specialist chats, and three fresh blind-judge chats. Copy the relevant artifacts between chats. Do not describe one chat that merely labels sections as agents as independent agent execution.

## xAI API — automated provider calls

Use `universal_runtime/run_universal.py` with provider `xai`, API key environment variable `XAI_API_KEY`, and an actual model ID. The example configuration uses an OpenAI-compatible Chat Completions interface. The API runtime makes separate requests per role and reconstructs logical continuity from the transcript; it does not create provider-native persistent agent sessions or automatically grant browser, shell, file, or MCP tools.

A Grok application subscription and xAI developer API access are separate. API use requires developer credentials and is billed under the xAI developer account.

Official developer documentation: https://docs.x.ai/developers/rest-api-reference/inference/chat
