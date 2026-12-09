# polythink-hosts

Writes the PolyThink Rust MCP server registration into the native configuration of a target project for Claude Code, Codex, Antigravity, Cursor, Gemini CLI, GitHub Copilot and OpenCode. The target project and PolyThink source checkout are separate paths, so the target can use any language. Existing non-PolyThink MCP entries and adjacent configuration sections are preserved.

Grok Build remains a manual/native-skill adapter because no stable, verified local MCP file schema is claimed here. The canonical role cards and V14 installer continue to install native subagents; this crate only connects the Rust MCP server and does not grant new host permissions.
