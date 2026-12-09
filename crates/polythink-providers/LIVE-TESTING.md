# Live provider smoke tests

These tests are intentionally ignored by ordinary `cargo test` runs. They make one real external provider request and can incur API charges.

## Local run

Set the real model ID and credentials in the environment, then explicitly acknowledge one paid call.

OpenAI:

```bash
export OPENAI_API_KEY="..."
export POLYTHINK_LIVE_PROVIDER=openai
export POLYTHINK_LIVE_MODEL="YOUR_ENABLED_MODEL_ID"
export POLYTHINK_LIVE_TEST_ACK=YES
cargo test -p polythink-providers --test live_smoke -- --ignored --nocapture
```

Anthropic:

```bash
export ANTHROPIC_API_KEY="..."
export POLYTHINK_LIVE_PROVIDER=anthropic
export POLYTHINK_LIVE_MODEL="YOUR_ENABLED_MODEL_ID"
export POLYTHINK_LIVE_TEST_ACK=YES
cargo test -p polythink-providers --test live_smoke -- --ignored --nocapture
```

Only the selected provider test makes a request. Each request is limited to 32 output tokens and a 45-second timeout. The test prints model, response length and usage metadata; it never prints the API key.

## GitHub Actions

Use the manual `PolyThink live provider smoke test` workflow. Configure GitHub repository environment `live-provider-tests` with the required API key secret. Select one provider and model ID, then type `YES`. The workflow is manual-only and never runs in ordinary CI. Add required reviewers to the GitHub environment for an additional approval step.

A passing smoke test confirms that the selected credential, endpoint and model ID worked for one minimal request at that time. It does not prove full-workflow quality, provider uptime, or future availability.
