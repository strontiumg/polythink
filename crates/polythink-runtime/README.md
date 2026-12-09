# polythink-runtime

A provider-neutral Rust runtime that maps PolyThink agent IDs to provider/model routes and dispatches prompt tasks through the bounded scheduler.

Current scope:
- Provider configuration is typed and rejects unknown/inline-secret fields.
- API keys are loaded from environment variables by `polythink-providers`.
- Role IDs map to provider IDs and model IDs.
- Agent tasks execute with a configured concurrency ceiling and per-agent timeout.
- Results preserve canonical roster order and distinguish success, failure, and timeout.

This crate is a model-call runtime foundation. It does not yet execute the full Lead/debate/judge/evolution state machine, nor does it launch host-native agent sessions.
