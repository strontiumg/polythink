//! Cross-provider role routing and bounded agent-call execution.
//!
//! The runtime maps each canonical PolyThink agent ID to a provider and model,
//! then invokes the configured provider clients through the bounded scheduler.
//! It is a model-call layer, not yet the complete Lead/debate/session workflow.

use polythink_orchestrator::{AgentOutcome, AgentTask, SchedulerError, execute_bounded};
use polythink_providers::{
    ChatMessage, Completion, CompletionRequest, ProviderClient, ProviderConfig, ProviderError,
};
use serde::Deserialize;
use std::{
    collections::{BTreeMap, HashMap},
    fs,
    num::NonZeroUsize,
    path::Path,
    sync::Arc,
    time::Duration,
};
use thiserror::Error;

pub const MAX_CONFIG_BYTES: u64 = 1_048_576;
pub const MAX_PARALLEL_AGENTS: usize = 64;
pub const MAX_AGENT_TIMEOUT_SECONDS: u64 = 600;

fn default_max_parallel() -> usize {
    5
}
fn default_timeout_seconds() -> u64 {
    180
}

#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ModelRoute {
    pub provider: String,
    pub model: String,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct RuntimeConfig {
    pub providers: BTreeMap<String, ProviderConfig>,
    pub routes: BTreeMap<String, ModelRoute>,
    #[serde(default = "default_max_parallel")]
    pub max_parallel: usize,
    #[serde(default = "default_timeout_seconds")]
    pub timeout_seconds: u64,
}

#[derive(Debug, Clone)]
pub struct AgentPrompt {
    pub system: String,
    pub prompt: String,
    pub max_tokens: u32,
    pub temperature: f64,
}

#[derive(Debug, Error)]
pub enum RuntimeError {
    #[error("invalid runtime configuration: {0}")]
    InvalidConfig(String),
    #[error("could not read runtime configuration: {0}")]
    Io(#[from] std::io::Error),
    #[error("invalid runtime configuration JSON: {0}")]
    Json(#[from] serde_json::Error),
    #[error("provider configuration failed: {0}")]
    Provider(#[from] ProviderError),
    #[error("scheduler configuration failed: {0:?}")]
    Scheduler(SchedulerError),
}

pub struct Runtime {
    clients: Arc<HashMap<String, Arc<ProviderClient>>>,
    routes: Arc<BTreeMap<String, ModelRoute>>,
    max_parallel: NonZeroUsize,
    timeout: Duration,
}

impl Runtime {
    pub fn from_file(path: &Path) -> Result<Self, RuntimeError> {
        if path.is_symlink() {
            return Err(RuntimeError::InvalidConfig(
                "runtime config must not be a symlink".into(),
            ));
        }
        let metadata = fs::metadata(path)?;
        if !metadata.is_file() || metadata.len() > MAX_CONFIG_BYTES {
            return Err(RuntimeError::InvalidConfig(
                "runtime config must be a regular file no larger than 1 MiB".into(),
            ));
        }
        let content = fs::read(path)?;
        Self::from_json(&content)
    }

    pub fn from_json(content: &[u8]) -> Result<Self, RuntimeError> {
        if content.len() as u64 > MAX_CONFIG_BYTES {
            return Err(RuntimeError::InvalidConfig(
                "runtime config exceeds the 1 MiB safety limit".into(),
            ));
        }
        let config: RuntimeConfig = serde_json::from_slice(content)?;
        Self::new(config)
    }

    pub fn new(config: RuntimeConfig) -> Result<Self, RuntimeError> {
        if config.providers.is_empty() {
            return Err(RuntimeError::InvalidConfig(
                "at least one provider must be configured".into(),
            ));
        }
        if config.routes.is_empty() {
            return Err(RuntimeError::InvalidConfig(
                "at least one agent/model route must be configured".into(),
            ));
        }
        if !(1..=MAX_PARALLEL_AGENTS).contains(&config.max_parallel) {
            return Err(RuntimeError::InvalidConfig(format!(
                "max_parallel must be between 1 and {MAX_PARALLEL_AGENTS}"
            )));
        }
        if !(1..=MAX_AGENT_TIMEOUT_SECONDS).contains(&config.timeout_seconds) {
            return Err(RuntimeError::InvalidConfig(format!(
                "timeout_seconds must be between 1 and {MAX_AGENT_TIMEOUT_SECONDS}"
            )));
        }

        for provider_id in config.providers.keys() {
            if provider_id.trim().is_empty() {
                return Err(RuntimeError::InvalidConfig(
                    "provider IDs must not be empty".into(),
                ));
            }
        }

        for (role_id, route) in &config.routes {
            if role_id.trim().is_empty() || route.model.trim().is_empty() {
                return Err(RuntimeError::InvalidConfig(
                    "role IDs and model identifiers must not be empty".into(),
                ));
            }
            if !config.providers.contains_key(&route.provider) {
                return Err(RuntimeError::InvalidConfig(format!(
                    "role {role_id} references unknown provider {}",
                    route.provider
                )));
            }
        }

        let mut clients = HashMap::with_capacity(config.providers.len());
        for (provider_id, provider_config) in config.providers {
            clients.insert(provider_id, Arc::new(ProviderClient::new(provider_config)?));
        }

        let max_parallel = NonZeroUsize::new(config.max_parallel)
            .ok_or_else(|| RuntimeError::InvalidConfig("max_parallel cannot be zero".into()))?;

        Ok(Self {
            clients: Arc::new(clients),
            routes: Arc::new(config.routes),
            max_parallel,
            timeout: Duration::from_secs(config.timeout_seconds),
        })
    }

    pub fn role_routes(&self) -> Vec<String> {
        self.routes.keys().cloned().collect()
    }

    pub async fn run_batch(
        &self,
        tasks: Vec<AgentTask<AgentPrompt>>,
    ) -> Result<Vec<AgentOutcome<Completion, String>>, RuntimeError> {
        let clients = Arc::clone(&self.clients);
        let routes = Arc::clone(&self.routes);
        let timeout = self.timeout;
        execute_bounded(
            tasks,
            self.max_parallel,
            timeout,
            move |agent_id, prompt| {
                let clients = Arc::clone(&clients);
                let routes = Arc::clone(&routes);
                async move {
                    let route = routes
                        .get(&agent_id)
                        .ok_or_else(|| format!("no model route configured for agent {agent_id}"))?;
                    let client = clients
                        .get(&route.provider)
                        .ok_or_else(|| format!("unknown provider {}", route.provider))?;
                    let request = CompletionRequest {
                        model: route.model.clone(),
                        system: prompt.system,
                        messages: vec![ChatMessage {
                            role: "user".into(),
                            content: prompt.prompt,
                        }],
                        max_tokens: prompt.max_tokens,
                        temperature: prompt.temperature,
                        timeout_seconds: timeout.as_secs(),
                    };
                    client
                        .complete(request)
                        .await
                        .map_err(|error| error.to_string())
                }
            },
        )
        .await
        .map_err(RuntimeError::Scheduler)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn local_provider() -> ProviderConfig {
        serde_json::from_str(
            r#"{"protocol":"openai_chat_completions","base_url":"http://localhost:11434/v1","auth":"none"}"#
        ).unwrap()
    }

    #[test]
    fn validates_provider_routes_and_builds_clients() {
        let mut providers = BTreeMap::new();
        providers.insert("local".into(), local_provider());
        let mut routes = BTreeMap::new();
        routes.insert(
            "pt-lead".into(),
            ModelRoute {
                provider: "local".into(),
                model: "test-model".into(),
            },
        );
        let runtime = Runtime::new(RuntimeConfig {
            providers,
            routes,
            max_parallel: 2,
            timeout_seconds: 30,
        })
        .unwrap();
        assert_eq!(runtime.role_routes(), vec!["pt-lead"]);
    }

    #[test]
    fn rejects_routes_to_unknown_providers() {
        let mut providers = BTreeMap::new();
        providers.insert("local".into(), local_provider());
        let mut routes = BTreeMap::new();
        routes.insert(
            "pt-lead".into(),
            ModelRoute {
                provider: "missing".into(),
                model: "test-model".into(),
            },
        );
        let error = match Runtime::new(RuntimeConfig {
            providers,
            routes,
            max_parallel: 1,
            timeout_seconds: 30,
        }) {
            Ok(_) => panic!("expected unknown provider route to fail"),
            Err(error) => error,
        };
        assert!(matches!(error, RuntimeError::InvalidConfig(_)));
    }

    #[test]
    fn rejects_unbounded_parallelism() {
        let mut providers = BTreeMap::new();
        providers.insert("local".into(), local_provider());
        let mut routes = BTreeMap::new();
        routes.insert(
            "pt-lead".into(),
            ModelRoute {
                provider: "local".into(),
                model: "test-model".into(),
            },
        );
        let error = match Runtime::new(RuntimeConfig {
            providers,
            routes,
            max_parallel: MAX_PARALLEL_AGENTS + 1,
            timeout_seconds: 30,
        }) {
            Ok(_) => panic!("expected parallelism validation to fail"),
            Err(error) => error,
        };
        assert!(matches!(error, RuntimeError::InvalidConfig(_)));
    }

    #[tokio::test]
    async fn reports_missing_agent_routes_without_calling_provider() {
        let mut providers = BTreeMap::new();
        providers.insert("local".into(), local_provider());
        let mut routes = BTreeMap::new();
        routes.insert(
            "pt-lead".into(),
            ModelRoute {
                provider: "local".into(),
                model: "test-model".into(),
            },
        );
        let runtime = Runtime::new(RuntimeConfig {
            providers,
            routes,
            max_parallel: 1,
            timeout_seconds: 5,
        })
        .unwrap();
        let outcomes = runtime
            .run_batch(vec![AgentTask {
                agent_id: "pt-unconfigured".into(),
                input: AgentPrompt {
                    system: "test".into(),
                    prompt: "this must not be sent".into(),
                    max_tokens: 10,
                    temperature: 0.0,
                },
            }])
            .await
            .unwrap();
        assert!(matches!(outcomes[0], AgentOutcome::Failed { .. }));
    }
}
