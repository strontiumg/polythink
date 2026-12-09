# PolyThink Universal API Runtime

This provider-neutral runner calls model APIs directly and routes the Lead and each specialist to different models/providers. It does not require the Claude Code, Codex, Antigravity, Cursor, OpenCode, or Grok Build application to be open. The runtime uses the 25 canonical role cards installed in the sibling `.polythink/agents/` directory.

## Supported API protocols

- `anthropic_messages`: Anthropic Messages API (Claude models).
- `openai_chat_completions`: OpenAI-compatible Chat Completions APIs. This includes OpenAI, xAI/Grok, OpenRouter, Google's Gemini OpenAI-compatible endpoint, Mistral's OpenAI-compatible endpoint, and compatible hosted or local servers.

Examples in `models.example.json` include OpenAI, Anthropic, xAI, OpenRouter, Gemini, Mistral, and a local Ollama endpoint. For other compatible providers, set the correct `base_url`, model ID, and API-key environment variable.

## Setup

Copy the example configuration:

```bash
cp models.example.json models.json
```

Set credentials only for the providers you select:

```bash
export ANTHROPIC_API_KEY="..."
export OPENAI_API_KEY="..."
export XAI_API_KEY="..."
export OPENROUTER_API_KEY="..."
export GEMINI_API_KEY="..."
export MISTRAL_API_KEY="..."
```

For local Ollama, the example uses `auth: "none"` and assumes its OpenAI-compatible API is listening at `http://localhost:11434/v1`. The runtime sends no Authorization header for that provider. Only use `auth: "none"` with a local or otherwise intentionally unauthenticated endpoint.

Edit `models.json` with actual model IDs. The `routing.lead` setting selects the Lead model; `routing.default_agent` selects the default specialist model; `routing.roles` overrides individual roles. This allows, for example, a Claude Lead, Gemini researcher, Grok contrarian, and OpenAI quantitative analyst. Optional `extra_body` values are merged into the OpenAI-compatible request body for provider-specific parameters such as supported reasoning-effort controls.

Never put API keys directly in the JSON file or commit it. API use is billed by the provider and is separate from app subscriptions.

## Run

```bash
python3 run_universal.py \
  --problem "Design a robust AI research system" \
  --workspace "/path/to/workspace" \
  --config models.json \
  --rounds 2
```

Add `--evolution-review` to run the separate ten-member Evolution Council after the task.

## Continuity and tools

The runtime makes stateless API requests and reconstructs logical agent continuity from saved exchanges. It does not create provider-native persistent agent sessions. This release performs text reasoning only; it does not execute web search, filesystem operations, shell commands, MCP tools, or code unless those capabilities are separately added to a provider adapter. Do not treat generated claims as verified tool output.

The OpenAI-compatible protocol is an interoperability surface, not a guarantee that every provider supports every optional parameter. If a provider rejects `reasoning_effort`, `max_tokens`, or another field, remove or change that provider's configuration and retest. Gemini and Mistral documentation describes their current compatible endpoint formats; these may differ in supported parameters.

## Tests and limitations

Offline tests use mocked HTTP responses and a local mock server. They validate endpoint construction and orchestration control flow, not live authentication, model availability, rate limits, account billing, or answer quality. A real run requires API keys or local endpoint availability, valid model IDs, provider access, and network access.


For another provider, add a `providers` entry using `protocol: "openai_chat_completions"`, the provider documented `base_url`, and the name of an API-key environment variable. Confirm the provider implements the compatible Chat Completions request and response schema; not every provider endpoint is interchangeable.
