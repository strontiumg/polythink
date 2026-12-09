# polythink-hosts

Writes the PolyThink Rust MCP server registration into the native configuration of a target project for Claude Code, Codex, Antigravity, Cursor, Gemini CLI, GitHub Copilot, OpenCode and Grok Build. The target project and PolyThink source checkout are separate paths, so the target can use any language. Existing non-PolyThink MCP entries and adjacent configuration sections are preserved.

Grok Build uses its documented Cursor-compatible `.cursor/mcp.json` project config and `.cursor/agents/` native role-card path. See https://docs.grok.com/build/agents-window/mcp. The canonical role cards and V14 installer continue to install native subagents; this crate only connects the Rust MCP server and does not grant new host permissions.
