# Generic Agent Skills adapter

The core skill follows the open Agent Skills folder convention: one skill directory containing `SKILL.md`, references, scripts, templates and benchmarks. Install it into a host's documented skill directory. Then map the shared role cards under `.polythink/portable-agents/` to that host's native subagent format.

A host that supports Agent Skills but not subagents can load the workflow instructions, but cannot honestly execute ten independent agents by itself. Use separate independent sessions manually or use the provider-neutral API runtime.


For standard chat products without native subagents (such as standard Claude chat, ChatGPT, Gemini chat, or standard Grok chat), use `.polythink/manual-chat/README.md` and the canonical role cards in `.polythink/agents/`. This requires separate conversations and manual handoffs; it is not automated orchestration.
