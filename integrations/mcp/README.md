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

MCP is a control-plane integration in Preview 0.1.0. It persists and validates workflow state. When the optional runtime config is present, it also calls configured model-provider APIs for explicit agent prompt batches; it does not start host-native subagent sessions or autonomously run the complete debate.


## Optional provider-backed batch tool

To enable `polythink_run_agent_batch`, copy `crates/polythink-runtime/runtime.example.json` to `.polythink/runtime.json`, edit model IDs, and set provider API keys in the MCP process environment. The MCP server reads this config at startup. Without it, the session and debate-state tools remain available; the provider-backed batch tool reports that it is not configured.

Do not put API-key values in the runtime JSON. Each configured model call incurs provider API charges. The host must authorize those calls and still controls the full Lead/debate workflow.
