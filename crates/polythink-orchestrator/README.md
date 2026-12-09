# polythink-orchestrator

Bounded-concurrency execution primitives for independent PolyThink agent tasks.

- Uses async futures with a configurable concurrency ceiling.
- Applies a per-agent timeout; dropping a timed-out future cancels that task.
- Returns completed, failed, and timed-out outcomes separately.
- Restores the original roster order in the returned results.
- Rejects empty and duplicate agent IDs.

This crate does not launch model providers by itself. Call it with a handler that invokes `polythink-providers` or a native host adapter.
