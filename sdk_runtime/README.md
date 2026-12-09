# PolyThink legacy Antigravity SDK runtime

This optional runner is retained for users who prefer the Google Antigravity Python SDK's workflow support. It is platform-specific. For Claude, Codex, OpenCode, Cursor, Grok, OpenRouter, or compatible model endpoints, use the provider-neutral runtime in `universal_runtime/` or the relevant native adapter.

The Antigravity SDK runner executes the fixed task Lead, ten task specialists, three blind judges, and task Meta-Evaluator. With `--evolution-review`, it then creates a separate Evolution Lead and ten specialist handles that inspect and debate system improvements. The Council outputs a candidate proposal only; it never deploys changes.

See the main V14 README for platform installation and the universal runtime documentation for cross-provider routing. SDK workflow APIs may be beta/preview and can change; the runtime has not been authenticated against a live account in this build environment.
