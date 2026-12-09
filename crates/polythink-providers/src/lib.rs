//! Async model-provider adapters for PolyThink.
//!
//! This crate intentionally accepts API-key environment-variable names rather
//! than inline credentials. Remote endpoints require HTTPS, redirects are
//! disabled, request and response sizes are bounded, and provider error bodies
//! are redacted before returning to callers.

use futures_util::StreamExt;
use reqwest::{Client, Method, Url, header};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{env, net::IpAddr, time::Duration};
use thiserror::Error;

pub const MAX_REQUEST_BYTES: usize = 4 * 1024 * 1024;
pub const MAX_RESPONSE_BYTES: usize = 8 * 1024 * 1024;
pub const MAX_TIMEOUT_SECONDS: u64 = 600;
pub const MAX_OUTPUT_TOKENS: u32 = 100_000;

#[derive(Debug, Clone, Copy, Deserialize, Serialize, PartialEq, Eq)]
pub enum Protocol {
    #[serde(rename = "openai_chat_completions")]
    OpenAiChatCompletions,
    #[serde(rename = "anthropic_messages")]
    AnthropicMessages,
}

#[derive(Debug, Clone, Copy, Deserialize, Serialize, PartialEq, Eq)]
pub enum AuthMode {
    #[serde(rename = "env")]
    Env,
    #[serde(rename = "none")]
    None,
}

#[derive(Debug, Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct ProviderConfig {
    pub protocol: Protocol,
    pub base_url: String,
    #[serde(default = "default_auth")]
    pub auth: AuthMode,
    pub api_key_env: Option<String>,
    #[serde(default = "default_anthropic_version")]
    pub anthropic_version: String,
}

fn default_auth() -> AuthMode {
    AuthMode::Env
}
fn default_anthropic_version() -> String {
    "2023-06-01".to_owned()
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
pub struct ChatMessage {
    pub role: String,
    pub content: String,
}

#[derive(Debug, Clone)]
pub struct CompletionRequest {
    pub model: String,
    pub system: String,
    pub messages: Vec<ChatMessage>,
    pub max_tokens: u32,
    pub temperature: f64,
    pub timeout_seconds: u64,
}

impl CompletionRequest {
    pub fn validate(&self) -> Result<(), ProviderError> {
        if self.model.trim().is_empty() {
            return Err(ProviderError::InvalidConfig(
                "model must not be empty".into(),
            ));
        }
        if self.max_tokens == 0 || self.max_tokens > MAX_OUTPUT_TOKENS {
            return Err(ProviderError::InvalidConfig(format!(
                "max_tokens must be between 1 and {MAX_OUTPUT_TOKENS}"
            )));
        }
        if self.timeout_seconds == 0 || self.timeout_seconds > MAX_TIMEOUT_SECONDS {
            return Err(ProviderError::InvalidConfig(format!(
                "timeout_seconds must be between 1 and {MAX_TIMEOUT_SECONDS}"
            )));
        }
        if !self.temperature.is_finite() || !(0.0..=2.0).contains(&self.temperature) {
            return Err(ProviderError::InvalidConfig(
                "temperature must be finite and between 0 and 2".into(),
            ));
        }
        for message in &self.messages {
            if !matches!(message.role.as_str(), "user" | "assistant") {
                return Err(ProviderError::InvalidConfig(
                    "message roles must be user or assistant".into(),
                ));
            }
        }
        Ok(())
    }
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub struct Completion {
    pub text: String,
    pub model: String,
    pub usage: Value,
}

#[derive(Debug, Error)]
pub enum ProviderError {
    #[error("invalid provider configuration: {0}")]
    InvalidConfig(String),
    #[error("missing API-key environment variable: {0}")]
    MissingApiKey(String),
    #[error("provider request failed: {0}")]
    Request(String),
    #[error("provider returned HTTP {status}: {detail}")]
    Http { status: u16, detail: String },
    #[error("provider response exceeded the {MAX_RESPONSE_BYTES}-byte safety limit")]
    ResponseTooLarge,
    #[error("provider request exceeded the {MAX_REQUEST_BYTES}-byte safety limit")]
    RequestTooLarge,
    #[error("provider returned invalid JSON")]
    InvalidJson,
    #[error("provider response did not match the selected protocol")]
    InvalidResponse,
    #[error("provider attempted an HTTP redirect; redirects are disabled")]
    RedirectBlocked,
}

pub struct ProviderClient {
    config: ProviderConfig,
    client: Client,
    api_key: Option<String>,
    base_url: Url,
}

impl ProviderClient {
    pub fn new(config: ProviderConfig) -> Result<Self, ProviderError> {
        let base_url = validate_endpoint(&config.base_url, config.auth)?;
        let api_key = resolve_api_key(&config)?;
        if config.protocol == Protocol::AnthropicMessages && api_key.is_none() {
            return Err(ProviderError::InvalidConfig(
                "Anthropic Messages requires an API key".into(),
            ));
        }

        let client = Client::builder()
            .redirect(reqwest::redirect::Policy::none())
            .connect_timeout(Duration::from_secs(20))
            .pool_idle_timeout(Duration::from_secs(90))
            .build()
            .map_err(|error| ProviderError::Request(error.to_string()))?;

        Ok(Self {
            config,
            client,
            api_key,
            base_url,
        })
    }

    pub fn protocol(&self) -> Protocol {
        self.config.protocol
    }

    pub async fn complete(&self, request: CompletionRequest) -> Result<Completion, ProviderError> {
        request.validate()?;
        let (url, payload, headers) = self.build_request(&request)?;
        let body = serde_json::to_vec(&payload).map_err(|_| ProviderError::InvalidJson)?;
        if body.len() > MAX_REQUEST_BYTES {
            return Err(ProviderError::RequestTooLarge);
        }

        let response = self
            .client
            .request(Method::POST, url)
            .headers(headers)
            .header(header::CONTENT_TYPE, "application/json")
            .timeout(Duration::from_secs(request.timeout_seconds))
            .body(body)
            .send()
            .await
            .map_err(|error| {
                if error.is_redirect() {
                    ProviderError::RedirectBlocked
                } else {
                    ProviderError::Request(error.to_string())
                }
            })?;

        let status = response.status();
        let mut stream = response.bytes_stream();
        let mut response_body = Vec::new();
        while let Some(chunk) = stream.next().await {
            let chunk = chunk.map_err(|error| ProviderError::Request(error.to_string()))?;
            if response_body.len().saturating_add(chunk.len()) > MAX_RESPONSE_BYTES {
                return Err(ProviderError::ResponseTooLarge);
            }
            response_body.extend_from_slice(&chunk);
        }

        let raw = String::from_utf8_lossy(&response_body).to_string();
        if !status.is_success() {
            let detail = redact(
                &raw.chars().take(2_000).collect::<String>(),
                self.api_key.as_deref(),
            );
            if status.is_redirection() {
                return Err(ProviderError::RedirectBlocked);
            }
            return Err(ProviderError::Http {
                status: status.as_u16(),
                detail,
            });
        }

        let value: Value =
            serde_json::from_slice(&response_body).map_err(|_| ProviderError::InvalidJson)?;
        parse_completion(self.config.protocol, value, &request.model)
    }

    fn build_request(
        &self,
        request: &CompletionRequest,
    ) -> Result<(Url, Value, header::HeaderMap), ProviderError> {
        let mut headers = header::HeaderMap::new();
        let url = match self.config.protocol {
            Protocol::OpenAiChatCompletions => {
                if let Some(key) = &self.api_key {
                    let value = format!("Bearer {key}").parse().map_err(|_| {
                        ProviderError::InvalidConfig("invalid bearer credential header".into())
                    })?;
                    headers.insert(header::AUTHORIZATION, value);
                }
                append_endpoint(&self.base_url, "/chat/completions")?
            }
            Protocol::AnthropicMessages => {
                let key = self.api_key.as_ref().ok_or_else(|| {
                    ProviderError::InvalidConfig("Anthropic Messages requires an API key".into())
                })?;
                let value = key
                    .parse()
                    .map_err(|_| ProviderError::InvalidConfig("invalid API key header".into()))?;
                headers.insert("x-api-key", value);
                let version = self.config.anthropic_version.parse().map_err(|_| {
                    ProviderError::InvalidConfig("invalid anthropic-version header".into())
                })?;
                headers.insert("anthropic-version", version);
                append_anthropic_endpoint(&self.base_url)?
            }
        };

        let payload = match self.config.protocol {
            Protocol::OpenAiChatCompletions => {
                let mut messages = vec![json!({"role":"system","content":request.system})];
                messages.extend(
                    request
                        .messages
                        .iter()
                        .map(|message| json!({"role":message.role,"content":message.content})),
                );
                json!({
                    "model": request.model,
                    "messages": messages,
                    "max_tokens": request.max_tokens,
                    "temperature": request.temperature
                })
            }
            Protocol::AnthropicMessages => {
                json!({
                    "model": request.model,
                    "system": request.system,
                    "messages": request.messages,
                    "max_tokens": request.max_tokens,
                    "temperature": request.temperature
                })
            }
        };
        Ok((url, payload, headers))
    }
}

fn resolve_api_key(config: &ProviderConfig) -> Result<Option<String>, ProviderError> {
    match config.auth {
        AuthMode::None => {
            if config.api_key_env.is_some() {
                return Err(ProviderError::InvalidConfig(
                    "api_key_env must be omitted when auth is none".into(),
                ));
            }
            Ok(None)
        }
        AuthMode::Env => {
            let name = config
                .api_key_env
                .as_deref()
                .ok_or_else(|| ProviderError::InvalidConfig("api_key_env is required".into()))?;
            if name.trim().is_empty()
                || !name
                    .chars()
                    .all(|ch| ch.is_ascii_alphanumeric() || ch == '_')
            {
                return Err(ProviderError::InvalidConfig(
                    "api_key_env must be an environment-variable name".into(),
                ));
            }
            let value =
                env::var(name).map_err(|_| ProviderError::MissingApiKey(name.to_owned()))?;
            if value.trim().is_empty() {
                return Err(ProviderError::MissingApiKey(name.to_owned()));
            }
            Ok(Some(value))
        }
    }
}

fn validate_endpoint(base_url: &str, auth: AuthMode) -> Result<Url, ProviderError> {
    let url = Url::parse(base_url).map_err(|_| {
        ProviderError::InvalidConfig("base_url must be an absolute HTTP(S) URL".into())
    })?;
    if !matches!(url.scheme(), "https" | "http")
        || url.host_str().is_none()
        || !url.username().is_empty()
        || url.password().is_some()
        || url.query().is_some()
        || url.fragment().is_some()
    {
        return Err(ProviderError::InvalidConfig(
            "base_url must not contain credentials, query parameters, or fragments".into(),
        ));
    }

    let host = url
        .host_str()
        .unwrap_or_default()
        .trim_start_matches('[')
        .trim_end_matches(']')
        .trim_end_matches('.')
        .to_ascii_lowercase();
    let local = host == "localhost" || host == "127.0.0.1" || host == "::1";
    let metadata_hosts = [
        "169.254.169.254",
        "169.254.170.2",
        "100.100.100.200",
        "metadata.google.internal",
        "metadata.azure.internal",
    ];
    let is_metadata_ip = host
        .parse::<IpAddr>()
        .ok()
        .is_some_and(|ip| ip.to_string() == "169.254.169.254" || ip.to_string() == "169.254.170.2");
    if metadata_hosts.contains(&host.as_str()) || is_metadata_ip {
        return Err(ProviderError::InvalidConfig(
            "cloud metadata endpoints are not valid providers".into(),
        ));
    }
    if url.scheme() == "http" && !(local && auth == AuthMode::None) {
        return Err(ProviderError::InvalidConfig(
            "plain HTTP is allowed only for unauthenticated localhost providers".into(),
        ));
    }
    if url.port().is_some_and(|port| port == 0) {
        return Err(ProviderError::InvalidConfig(
            "base_url port is invalid".into(),
        ));
    }
    Ok(url)
}

fn append_endpoint(base: &Url, suffix: &str) -> Result<Url, ProviderError> {
    let raw = base.as_str().trim_end_matches('/');
    let endpoint = if raw.ends_with(suffix) {
        raw.to_owned()
    } else {
        format!("{raw}{suffix}")
    };
    Url::parse(&endpoint)
        .map_err(|_| ProviderError::InvalidConfig("provider endpoint is malformed".into()))
}

fn append_anthropic_endpoint(base: &Url) -> Result<Url, ProviderError> {
    let raw = base.as_str().trim_end_matches('/');
    let endpoint = if raw.ends_with("/v1/messages") {
        raw.to_owned()
    } else if raw.ends_with("/v1") {
        format!("{raw}/messages")
    } else {
        format!("{raw}/v1/messages")
    };
    Url::parse(&endpoint)
        .map_err(|_| ProviderError::InvalidConfig("Anthropic endpoint is malformed".into()))
}

fn parse_completion(
    protocol: Protocol,
    value: Value,
    requested_model: &str,
) -> Result<Completion, ProviderError> {
    match protocol {
        Protocol::OpenAiChatCompletions => {
            let content = value["choices"][0]["message"]["content"]
                .as_str()
                .ok_or(ProviderError::InvalidResponse)?;
            Ok(Completion {
                text: content.to_owned(),
                model: value["model"]
                    .as_str()
                    .unwrap_or(requested_model)
                    .to_owned(),
                usage: value.get("usage").cloned().unwrap_or(Value::Null),
            })
        }
        Protocol::AnthropicMessages => {
            let content = value["content"]
                .as_array()
                .ok_or(ProviderError::InvalidResponse)?;
            let text = content
                .iter()
                .filter(|part| part["type"].as_str() == Some("text"))
                .filter_map(|part| part["text"].as_str())
                .collect::<Vec<_>>()
                .join("\n");
            Ok(Completion {
                text,
                model: value["model"]
                    .as_str()
                    .unwrap_or(requested_model)
                    .to_owned(),
                usage: value.get("usage").cloned().unwrap_or(Value::Null),
            })
        }
    }
}

fn redact(input: &str, secret: Option<&str>) -> String {
    match secret.filter(|value| !value.is_empty()) {
        Some(secret) => input.replace(secret, "[REDACTED]"),
        None => input.to_owned(),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn validates_remote_https_and_local_unauthenticated_http() {
        assert!(validate_endpoint("https://api.example.com/v1", AuthMode::Env).is_ok());
        assert!(validate_endpoint("http://127.0.0.1:11434/v1", AuthMode::None).is_ok());
        assert!(validate_endpoint("http://localhost:1234/v1", AuthMode::None).is_ok());
        assert!(validate_endpoint("http://api.example.com/v1", AuthMode::None).is_err());
        assert!(validate_endpoint("http://localhost:1234/v1", AuthMode::Env).is_err());
    }

    #[test]
    fn rejects_credentials_query_fragments_and_metadata_hosts() {
        let credential_url = format!(
            "{}{}{}{}{}",
            "https://", "user", ":", "pass", "@example.com/v1"
        );
        assert!(validate_endpoint(&credential_url, AuthMode::Env).is_err());
        assert!(validate_endpoint("https://api.example.com/v1?token=abc", AuthMode::Env).is_err());
        assert!(validate_endpoint("https://api.example.com/v1#fragment", AuthMode::Env).is_err());
        assert!(validate_endpoint("http://169.254.169.254/latest", AuthMode::None).is_err());
        assert!(
            validate_endpoint("http://metadata.google.internal/latest", AuthMode::None).is_err()
        );
    }

    #[test]
    fn provider_config_uses_the_v14_protocol_identifiers() {
        let config: ProviderConfig = serde_json::from_str(
            r#"{"protocol":"openai_chat_completions","base_url":"https://api.example.com/v1","auth":"env","api_key_env":"OPENAI_API_KEY"}"#
        ).unwrap();
        assert_eq!(config.protocol, Protocol::OpenAiChatCompletions);
        assert_eq!(config.auth, AuthMode::Env);

        let anthropic: ProviderConfig = serde_json::from_str(
            r#"{"protocol":"anthropic_messages","base_url":"https://api.anthropic.com","api_key_env":"ANTHROPIC_API_KEY"}"#
        ).unwrap();
        assert_eq!(anthropic.protocol, Protocol::AnthropicMessages);
        assert_eq!(anthropic.auth, AuthMode::Env);
    }

    #[test]
    fn rejects_inline_secret_fields_in_provider_config() {
        let result = serde_json::from_str::<ProviderConfig>(
            r#"{"protocol":"openai_chat_completions","base_url":"https://api.example.com/v1","auth":"env","api_key_env":"OPENAI_API_KEY","api_key":"leaked"}"#,
        );
        assert!(result.is_err());
    }

    #[test]
    fn validates_request_limits_and_roles() {
        let request = CompletionRequest {
            model: "model-a".into(),
            system: "system".into(),
            messages: vec![ChatMessage {
                role: "user".into(),
                content: "hi".into(),
            }],
            max_tokens: 100,
            temperature: 0.2,
            timeout_seconds: 30,
        };
        assert!(request.validate().is_ok());
        let mut invalid = request.clone();
        invalid.temperature = f64::NAN;
        assert!(invalid.validate().is_err());
        let mut invalid = request.clone();
        invalid.messages[0].role = "system".into();
        assert!(invalid.validate().is_err());
    }

    #[test]
    fn parses_both_provider_protocols() {
        let openai = json!({
            "model":"model-x",
            "choices":[{"message":{"content":"hello"}}],
            "usage":{"total_tokens":12}
        });
        let parsed = parse_completion(Protocol::OpenAiChatCompletions, openai, "fallback").unwrap();
        assert_eq!(parsed.text, "hello");
        assert_eq!(parsed.model, "model-x");

        let anthropic = json!({
            "model":"claude-test",
            "content":[{"type":"text","text":"hello"},{"type":"text","text":"world"}],
            "usage":{"input_tokens":4}
        });
        let parsed = parse_completion(Protocol::AnthropicMessages, anthropic, "fallback").unwrap();
        assert_eq!(parsed.text, "hello\nworld");
    }
}
