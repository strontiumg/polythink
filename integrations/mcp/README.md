# PolyThink MCP integration

The Rust MCP server exposes the PolyThink session/debate state machine to compatible AI hosts.

See [Rust Engine Preview](../../docs/RUST-ENGINE.md) for build and setup instructions.

Build:

```bash
cargo build --release -p polythink-mcp
```

Run:

```bash
./target/release/polythink-mcp
```

The server uses stdio and stores local state in `.polythink/engine.sqlite3` relative to its working directory.

Example host configuration:

```json
{
  "mcpServers": {
    "polythink": {
      "command": "/absolute/path/to/polythink/target/release/polythink-mcp",
      "args": []
    }
  }
}
```

MCP is a control-plane integration in Preview 0.1.0. It persists and validates workflow state; it does not yet call model providers or start host-native subagents.
