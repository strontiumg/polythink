//! Native MCP bridge configuration for PolyThink-compatible agent hosts.
//!
//! This installs only the Rust MCP server connection. Canonical skills and
//! native subagent role files continue to be installed by the V14 installer.

use serde_json::{Map as JsonMap, Value as JsonValue, json};
use std::{
    fs,
    path::{Path, PathBuf},
};
use thiserror::Error;
use uuid::Uuid;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ConfigFormat {
    JsonMcpServers,
    OpenCodeJson,
    CodexToml,
    ManualOnly,
}

#[derive(Debug, Clone, Copy)]
pub struct HostDefinition {
    pub id: &'static str,
    pub name: &'static str,
    pub config_path: Option<&'static str>,
    pub agent_path: &'static str,
    pub format: ConfigFormat,
    pub documentation_url: &'static str,
}

pub const HOSTS: [HostDefinition; 8] = [
    HostDefinition {
        id: "claude-code",
        name: "Claude Code",
        config_path: Some(".mcp.json"),
        agent_path: ".claude/agents/",
        format: ConfigFormat::JsonMcpServers,
        documentation_url: "https://code.claude.com/docs/en/mcp",
    },
    HostDefinition {
        id: "codex",
        name: "OpenAI Codex",
        config_path: Some(".codex/config.toml"),
        agent_path: ".codex/agents/",
        format: ConfigFormat::CodexToml,
        documentation_url: "https://developers.openai.com/codex/mcp",
    },
    HostDefinition {
        id: "antigravity",
        name: "Google Antigravity",
        config_path: Some(".agents/mcp_config.json"),
        agent_path: ".agents/agents/",
        format: ConfigFormat::JsonMcpServers,
        documentation_url: "https://antigravity.google/docs/mcp/",
    },
    HostDefinition {
        id: "cursor",
        name: "Cursor",
        config_path: Some(".cursor/mcp.json"),
        agent_path: ".cursor/agents/",
        format: ConfigFormat::JsonMcpServers,
        documentation_url: "https://cursor.com/docs/mcp",
    },
    HostDefinition {
        id: "gemini-cli",
        name: "Gemini CLI",
        config_path: Some(".gemini/settings.json"),
        agent_path: ".gemini/agents/",
        format: ConfigFormat::JsonMcpServers,
        documentation_url: "https://geminicli.com/docs/tools/mcp-server/",
    },
    HostDefinition {
        id: "github-copilot",
        name: "GitHub Copilot",
        config_path: Some(".mcp.json"),
        agent_path: ".github/agents/",
        format: ConfigFormat::JsonMcpServers,
        documentation_url: "https://docs.github.com/en/copilot/concepts/customizations/mcp",
    },
    HostDefinition {
        id: "opencode",
        name: "OpenCode",
        config_path: Some("opencode.json"),
        agent_path: ".opencode/agents/",
        format: ConfigFormat::OpenCodeJson,
        documentation_url: "https://opencode.ai/docs/mcp-servers",
    },
    HostDefinition {
        id: "grok-build",
        name: "Grok Build",
        config_path: Some(".cursor/mcp.json"),
        agent_path: ".cursor/agents/",
        format: ConfigFormat::JsonMcpServers,
        documentation_url: "https://docs.grok.com/build/agents-window/mcp",
    },
];

#[derive(Debug, Clone)]
pub struct InstalledBridge {
    pub host: String,
    pub config_path: PathBuf,
    pub server_name: String,
    pub native_agent_path: String,
}

#[derive(Debug, Error)]
pub enum HostBridgeError {
    #[error("unsupported host: {0}")]
    UnsupportedHost(String),
    #[error(
        "host uses an existing native skill/subagent adapter; MCP config is not automated: {0}"
    )]
    ManualOnly(String),
    #[error("workspace path is invalid: {0}")]
    InvalidWorkspace(String),
    #[error("existing host config is invalid: {0}")]
    InvalidConfig(String),
    #[error("I/O error: {0}")]
    Io(#[from] std::io::Error),
    #[error("JSON error: {0}")]
    Json(#[from] serde_json::Error),
    #[error("TOML error: {0}")]
    Toml(#[from] toml::ser::Error),
}

pub fn host_definition(id: &str) -> Result<&'static HostDefinition, HostBridgeError> {
    HOSTS
        .iter()
        .find(|host| host.id == id)
        .ok_or_else(|| HostBridgeError::UnsupportedHost(id.to_owned()))
}

pub fn install_mcp_bridge(
    host_project: &Path,
    polythink_repo: &Path,
    host_id: &str,
    cargo_command: &str,
) -> Result<InstalledBridge, HostBridgeError> {
    let host = host_definition(host_id)?;
    if host.format == ConfigFormat::ManualOnly {
        return Err(HostBridgeError::ManualOnly(host.name.into()));
    }
    if cargo_command.trim().is_empty() {
        return Err(HostBridgeError::InvalidConfig(
            "cargo command must not be empty".into(),
        ));
    }

    // The target project can be any language. The PolyThink checkout is a
    // separate path used only for the Cargo manifest invoked by the MCP host.
    let host_project = host_project
        .canonicalize()
        .map_err(|error| HostBridgeError::InvalidWorkspace(error.to_string()))?;
    if !host_project.is_dir() {
        return Err(HostBridgeError::InvalidWorkspace(
            "target project must be an existing directory".into(),
        ));
    }
    let polythink_repo = polythink_repo
        .canonicalize()
        .map_err(|error| HostBridgeError::InvalidWorkspace(error.to_string()))?;
    if !polythink_repo.is_dir()
        || !polythink_repo.join("Cargo.toml").is_file()
        || !polythink_repo
            .join("crates/polythink-mcp/Cargo.toml")
            .is_file()
    {
        return Err(HostBridgeError::InvalidWorkspace(
            "polythink_repo must be a PolyThink checkout containing Cargo.toml and crates/polythink-mcp/Cargo.toml".into(),
        ));
    }
    let manifest = polythink_repo
        .join("Cargo.toml")
        .to_string_lossy()
        .to_string();
    let workspace_text = host_project.to_string_lossy().to_string();
    let args = vec![
        "run".to_owned(),
        "--manifest-path".to_owned(),
        manifest,
        "-p".to_owned(),
        "polythink-mcp".to_owned(),
    ];
    let relative = host.config_path.expect("non-manual host has a config path");
    let config_path = host_project.join(relative);
    let parent = config_path.parent().expect("config path has parent");
    if parent.exists() && fs::symlink_metadata(parent)?.file_type().is_symlink() {
        return Err(HostBridgeError::InvalidConfig(
            "host config directory must not be a symlink".into(),
        ));
    }
    fs::create_dir_all(parent)?;
    if config_path.exists() && fs::symlink_metadata(&config_path)?.file_type().is_symlink() {
        return Err(HostBridgeError::InvalidConfig(
            "host config file must not be a symlink".into(),
        ));
    }

    match host.format {
        ConfigFormat::JsonMcpServers => {
            let mut root = read_json_object(&config_path)?;
            let servers = root
                .entry(String::from("mcpServers"))
                .or_insert_with(|| JsonValue::Object(JsonMap::new()));
            let servers = servers.as_object_mut().ok_or_else(|| {
                HostBridgeError::InvalidConfig("mcpServers must be a JSON object".into())
            })?;
            servers.insert(
                "polythink".into(),
                json!({
                    "command": cargo_command,
                    "args": args,
                    "env": { "POLYTHINK_WORKSPACE": workspace_text }
                }),
            );
            write_json(&config_path, &JsonValue::Object(root))?;
        }
        ConfigFormat::OpenCodeJson => {
            let mut root = read_json_object(&config_path)?;
            let mcp = root
                .entry(String::from("mcp"))
                .or_insert_with(|| JsonValue::Object(JsonMap::new()));
            let mcp = mcp.as_object_mut().ok_or_else(|| {
                HostBridgeError::InvalidConfig("mcp must be a JSON object".into())
            })?;
            let servers = mcp
                .entry(String::from("servers"))
                .or_insert_with(|| JsonValue::Object(JsonMap::new()));
            let servers = servers.as_object_mut().ok_or_else(|| {
                HostBridgeError::InvalidConfig("mcp.servers must be a JSON object".into())
            })?;
            let mut command = vec![cargo_command.to_owned()];
            command.extend(args);
            servers.insert(
                "polythink".into(),
                json!({
                    "type": "local",
                    "command": command,
                    "environment": { "POLYTHINK_WORKSPACE": workspace_text },
                    "cwd": workspace_text
                }),
            );
            write_json(&config_path, &JsonValue::Object(root))?;
        }
        ConfigFormat::CodexToml => {
            let mut root = read_toml(&config_path)?;
            let table = root.as_table_mut().ok_or_else(|| {
                HostBridgeError::InvalidConfig("Codex config root must be a TOML table".into())
            })?;
            let servers = table
                .entry(String::from("mcp_servers"))
                .or_insert_with(|| toml::Value::Table(toml::map::Map::new()));
            let servers = servers.as_table_mut().ok_or_else(|| {
                HostBridgeError::InvalidConfig("mcp_servers must be a TOML table".into())
            })?;
            let mut entry = toml::map::Map::new();
            entry.insert("command".into(), toml::Value::String(cargo_command.into()));
            entry.insert(
                "args".into(),
                toml::Value::Array(args.into_iter().map(toml::Value::String).collect()),
            );
            entry.insert(
                "env".into(),
                toml::Value::Table(
                    [(
                        "POLYTHINK_WORKSPACE".into(),
                        toml::Value::String(workspace_text),
                    )]
                    .into_iter()
                    .collect(),
                ),
            );
            servers.insert("polythink".into(), toml::Value::Table(entry));
            write_toml(&config_path, &root)?;
        }
        ConfigFormat::ManualOnly => return Err(HostBridgeError::ManualOnly(host.name.into())),
    }

    Ok(InstalledBridge {
        host: host.name.into(),
        config_path,
        server_name: "polythink".into(),
        native_agent_path: host.agent_path.into(),
    })
}

fn read_json_object(path: &Path) -> Result<JsonMap<String, JsonValue>, HostBridgeError> {
    if !path.exists() {
        return Ok(JsonMap::new());
    }
    let value: JsonValue = serde_json::from_slice(&fs::read(path)?)
        .map_err(|error| HostBridgeError::InvalidConfig(error.to_string()))?;
    value.as_object().cloned().ok_or_else(|| {
        HostBridgeError::InvalidConfig("host config root must be a JSON object".into())
    })
}

fn write_json(path: &Path, value: &JsonValue) -> Result<(), HostBridgeError> {
    let bytes = serde_json::to_vec_pretty(value)?;
    atomic_write(path, &bytes)?;
    Ok(())
}

fn read_toml(path: &Path) -> Result<toml::Value, HostBridgeError> {
    if !path.exists() {
        return Ok(toml::Value::Table(toml::map::Map::new()));
    }
    let raw = fs::read_to_string(path)?;
    toml::from_str(&raw).map_err(|error| HostBridgeError::InvalidConfig(error.to_string()))
}

fn write_toml(path: &Path, value: &toml::Value) -> Result<(), HostBridgeError> {
    let raw = toml::to_string_pretty(value).map_err(HostBridgeError::Toml)?;
    atomic_write(path, raw.as_bytes())?;
    Ok(())
}

fn atomic_write(path: &Path, bytes: &[u8]) -> Result<(), std::io::Error> {
    let temp = path.with_extension(format!("polythink-tmp-{}", Uuid::new_v4()));
    fs::write(&temp, bytes)?;
    #[cfg(windows)]
    if path.exists() {
        let backup = path.with_extension(format!("polythink-backup-{}", Uuid::new_v4()));
        fs::rename(path, &backup)?;
        match fs::rename(&temp, path) {
            Ok(()) => {
                let _ = fs::remove_file(backup);
            }
            Err(error) => {
                let _ = fs::rename(backup, path);
                let _ = fs::remove_file(&temp);
                return Err(error);
            }
        }
    } else {
        fs::rename(temp, path)?;
    }
    #[cfg(not(windows))]
    fs::rename(temp, path)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn locations() -> (tempfile::TempDir, tempfile::TempDir) {
        let project = tempfile::tempdir().unwrap();
        let poly = tempfile::tempdir().unwrap();
        fs::write(poly.path().join("Cargo.toml"), "[workspace]\n").unwrap();
        let mcp_manifest = poly.path().join("crates/polythink-mcp/Cargo.toml");
        fs::create_dir_all(mcp_manifest.parent().unwrap()).unwrap();
        fs::write(mcp_manifest, "[package]\nname = \"polythink-mcp\"\n").unwrap();
        (project, poly)
    }

    #[test]
    fn installs_cursor_bridge_into_non_rust_project_and_preserves_other_servers() {
        let (project, poly) = locations();
        let config = project.path().join(".cursor/mcp.json");
        fs::create_dir_all(config.parent().unwrap()).unwrap();
        fs::write(
            &config,
            r#"{"mcpServers":{"existing":{"command":"node","args":["server.js"]}}}"#,
        )
        .unwrap();

        let result = install_mcp_bridge(project.path(), poly.path(), "cursor", "cargo").unwrap();
        assert!(result.config_path.ends_with(".cursor/mcp.json"));
        let value: JsonValue = serde_json::from_slice(&fs::read(config).unwrap()).unwrap();
        assert!(value["mcpServers"]["existing"].is_object());
        assert_eq!(
            value["mcpServers"]["polythink"]["env"]["POLYTHINK_WORKSPACE"].as_str(),
            Some(
                project
                    .path()
                    .canonicalize()
                    .unwrap()
                    .to_string_lossy()
                    .as_ref()
            )
        );
        assert_eq!(
            value["mcpServers"]["polythink"]["args"][2].as_str(),
            Some(
                poly.path()
                    .canonicalize()
                    .unwrap()
                    .join("Cargo.toml")
                    .to_string_lossy()
                    .as_ref()
            )
        );
    }

    #[test]
    fn installs_opencode_bridge_with_native_command_array() {
        let (project, poly) = locations();
        install_mcp_bridge(project.path(), poly.path(), "opencode", "cargo").unwrap();
        let value: JsonValue =
            serde_json::from_slice(&fs::read(project.path().join("opencode.json")).unwrap())
                .unwrap();
        assert_eq!(value["mcp"]["servers"]["polythink"]["type"], "local");
        assert!(value["mcp"]["servers"]["polythink"]["command"].is_array());
        assert!(
            value["mcp"]["servers"]["polythink"]
                .get("enabled")
                .is_none()
        );
        assert_eq!(
            value["mcp"]["servers"]["polythink"]["cwd"].as_str(),
            Some(
                project
                    .path()
                    .canonicalize()
                    .unwrap()
                    .to_string_lossy()
                    .as_ref()
            )
        );
    }

    #[test]
    fn installs_codex_toml_and_preserves_other_config() {
        let (project, poly) = locations();
        let config = project.path().join(".codex/config.toml");
        fs::create_dir_all(config.parent().unwrap()).unwrap();
        fs::write(&config, "[profiles.default]\nmodel = \"test\"\n").unwrap();
        install_mcp_bridge(project.path(), poly.path(), "codex", "cargo").unwrap();
        let value: toml::Value = toml::from_str(&fs::read_to_string(config).unwrap()).unwrap();
        assert_eq!(value["profiles"]["default"]["model"].as_str(), Some("test"));
        assert_eq!(
            value["mcp_servers"]["polythink"]["command"].as_str(),
            Some("cargo")
        );
        assert_eq!(
            value["mcp_servers"]["polythink"]["args"][2].as_str(),
            Some(
                poly.path()
                    .canonicalize()
                    .unwrap()
                    .join("Cargo.toml")
                    .to_string_lossy()
                    .as_ref()
            )
        );
    }

    #[test]
    fn installs_grok_build_agents_window_bridge_using_cursor_compatible_mcp_config() {
        let (project, poly) = locations();
        let installed =
            install_mcp_bridge(project.path(), poly.path(), "grok-build", "cargo").unwrap();
        assert!(installed.config_path.ends_with(".cursor/mcp.json"));
        assert_eq!(installed.native_agent_path, ".cursor/agents/");
        let value: JsonValue =
            serde_json::from_slice(&fs::read(installed.config_path).unwrap()).unwrap();
        assert!(value["mcpServers"]["polythink"].is_object());
        assert_eq!(
            value["mcpServers"]["polythink"]["env"]["POLYTHINK_WORKSPACE"].as_str(),
            Some(
                project
                    .path()
                    .canonicalize()
                    .unwrap()
                    .to_string_lossy()
                    .as_ref()
            )
        );
        assert_eq!(
            value["mcpServers"]["polythink"]["args"][2].as_str(),
            Some(
                poly.path()
                    .canonicalize()
                    .unwrap()
                    .join("Cargo.toml")
                    .to_string_lossy()
                    .as_ref()
            )
        );
    }

    #[test]
    fn refuses_a_non_polythink_source_directory() {
        let (project, other) = locations();
        fs::remove_file(other.path().join("crates/polythink-mcp/Cargo.toml")).unwrap();
        assert!(matches!(
            install_mcp_bridge(project.path(), other.path(), "cursor", "cargo"),
            Err(HostBridgeError::InvalidWorkspace(_))
        ));
    }
}
