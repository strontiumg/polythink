# polythink-providers

Asynchronous provider clients for the Anthropic Messages API and OpenAI-compatible Chat Completions APIs.

Security properties:
- remote endpoints require HTTPS;
- plain HTTP is restricted to unauthenticated localhost;
- redirects are disabled;
- credentials are referenced by environment-variable name only;
- config structs reject unknown fields such as inline API keys;
- request, response, timeout, token, and temperature limits are bounded;
- provider error content is redacted before returning.

This crate performs one model completion per call. Role scheduling, budgets, retries, persistent history, and tool execution belong to higher runtime layers.
