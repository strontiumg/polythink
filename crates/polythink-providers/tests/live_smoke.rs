use polythink_providers::{
    ChatMessage, CompletionRequest, Protocol, ProviderClient, ProviderConfig,
};
use std::env;

fn selected_provider(expected: &str) -> bool {
    env::var("POLYTHINK_LIVE_PROVIDER").as_deref() == Ok(expected)
}

fn selected_model() -> String {
    env::var("POLYTHINK_LIVE_MODEL")
        .expect("POLYTHINK_LIVE_MODEL must contain a real provider model ID")
}

fn live_request() -> CompletionRequest {
    CompletionRequest {
        model: selected_model(),
        system: "You are a provider connectivity smoke test. Follow the user request exactly."
            .into(),
        messages: vec![ChatMessage {
            role: "user".into(),
            content: "Reply with exactly POLYTHINK_LIVE_OK".into(),
        }],
        max_tokens: 32,
        temperature: 0.0,
        timeout_seconds: 45,
    }
}

#[tokio::test]
#[ignore = "makes one paid OpenAI API request; run only after explicit cost approval"]
async fn openai_live_api_smoke() {
    if !selected_provider("openai") {
        return;
    }
    assert_eq!(
        env::var("POLYTHINK_LIVE_TEST_ACK").as_deref(),
        Ok("YES"),
        "set POLYTHINK_LIVE_TEST_ACK=YES only after approving one paid smoke-test call"
    );
    let config: ProviderConfig = serde_json::from_value(serde_json::json!({
        "protocol": "openai_chat_completions",
        "base_url": "https://api.openai.com/v1",
        "auth": "env",
        "api_key_env": "OPENAI_API_KEY"
    }))
    .unwrap();
    assert_eq!(config.protocol, Protocol::OpenAiChatCompletions);
    let client = ProviderClient::new(config).unwrap();
    let response = client.complete(live_request()).await.unwrap();
    assert!(
        !response.text.trim().is_empty(),
        "provider returned empty text"
    );
    assert!(
        !response.model.trim().is_empty(),
        "provider did not identify its model"
    );
    eprintln!(
        "OpenAI live smoke test passed; model={}, chars={}, usage={}",
        response.model,
        response.text.len(),
        response.usage
    );
}

#[tokio::test]
#[ignore = "makes one paid Anthropic API request; run only after explicit cost approval"]
async fn anthropic_live_api_smoke() {
    if !selected_provider("anthropic") {
        return;
    }
    assert_eq!(
        env::var("POLYTHINK_LIVE_TEST_ACK").as_deref(),
        Ok("YES"),
        "set POLYTHINK_LIVE_TEST_ACK=YES only after approving one paid smoke-test call"
    );
    let config: ProviderConfig = serde_json::from_value(serde_json::json!({
        "protocol": "anthropic_messages",
        "base_url": "https://api.anthropic.com",
        "auth": "env",
        "api_key_env": "ANTHROPIC_API_KEY",
        "anthropic_version": "2023-06-01"
    }))
    .unwrap();
    assert_eq!(config.protocol, Protocol::AnthropicMessages);
    let client = ProviderClient::new(config).unwrap();
    let response = client.complete(live_request()).await.unwrap();
    assert!(
        !response.text.trim().is_empty(),
        "provider returned empty text"
    );
    assert!(
        !response.model.trim().is_empty(),
        "provider did not identify its model"
    );
    eprintln!(
        "Anthropic live smoke test passed; model={}, chars={}, usage={}",
        response.model,
        response.text.len(),
        response.usage
    );
}
