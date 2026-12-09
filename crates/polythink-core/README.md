# polythink-core

Typed domain model and state machine for PolyThink sessions.

It owns plan versions and enforces the bilateral exchange:
agent challenge → Lead response → same-agent rebuttal → Lead resolution.

No provider APIs or IDE-specific launch code live in this crate.
