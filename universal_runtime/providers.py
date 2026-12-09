#!/usr/bin/env python3
"""Provider-neutral model calls for PolyThink (stdlib only)."""
from __future__ import annotations

import json
import math
import os
import urllib.error
import urllib.request
from urllib.parse import urlsplit
from dataclasses import dataclass
from typing import Any


class ProviderError(RuntimeError):
    pass


MAX_REQUEST_BYTES = 4 * 1024 * 1024
MAX_RESPONSE_BYTES = 8 * 1024 * 1024
MAX_TIMEOUT_SECONDS = 600
MAX_TOKENS = 100_000


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never forward API requests or credentials to a redirect destination."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _validate_endpoint(base_url: str, auth_mode: str) -> None:
    """Require TLS for remote endpoints; allow plain HTTP only for local unauthenticated models."""
    try:
        parsed = urlsplit(base_url)
        hostname = (parsed.hostname or "").lower()
        port = parsed.port  # Access validates malformed/out-of-range ports.
    except ValueError as exc:
        raise ProviderError("Provider base_url is malformed") from exc
    if parsed.scheme not in ("https", "http") or not hostname:
        raise ProviderError("Provider base_url must be an absolute HTTPS URL")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ProviderError("Provider base_url must not contain credentials, query parameters, or fragments")
    metadata_hosts = {
        "169.254.169.254", "169.254.170.2", "100.100.100.200",
        "metadata.google.internal", "metadata.azure.internal",
    }
    if hostname.rstrip(".") in metadata_hosts:
        raise ProviderError("Cloud metadata endpoints are not valid model providers")
    if parsed.scheme == "http":
        local_names = {"localhost", "127.0.0.1", "::1"}
        if auth_mode != "none" or hostname not in local_names:
            raise ProviderError("Plain HTTP is allowed only for unauthenticated localhost model endpoints")
    if port is not None and not (1 <= port <= 65535):
        raise ProviderError("Provider base_url port is invalid")


def _redact(text: str, secrets: tuple[str, ...]) -> str:
    for secret in secrets:
        if secret:
            text = text.replace(secret, "[REDACTED]")
    return text


@dataclass
class Completion:
    text: str
    model: str
    usage: dict[str, Any]
    raw: dict[str, Any]


def _post_json(url: str, headers: dict[str, str], payload: dict[str, Any], timeout: int, secrets: tuple[str, ...] = ()) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    if len(data) > MAX_REQUEST_BYTES:
        raise ProviderError(f"Provider request exceeded the {MAX_REQUEST_BYTES}-byte safety limit")
    request = urllib.request.Request(url, data=data, headers={**headers, "Content-Type": "application/json"}, method="POST")
    opener = urllib.request.build_opener(_NoRedirect())
    try:
        with opener.open(request, timeout=timeout) as response:
            raw_bytes = response.read(MAX_RESPONSE_BYTES + 1)
            if len(raw_bytes) > MAX_RESPONSE_BYTES:
                raise ProviderError(f"Provider response exceeded the {MAX_RESPONSE_BYTES}-byte safety limit")
            raw = raw_bytes.decode("utf-8", errors="replace")
            return json.loads(raw)
    except urllib.error.HTTPError as exc:
        # Do not echo request headers or credentials into an error report.
        detail = exc.read(4096).decode("utf-8", errors="replace")
        detail = _redact(detail[:2000], secrets)
        if exc.code in (301, 302, 303, 307, 308):
            raise ProviderError("Provider endpoint attempted an HTTP redirect; redirects are blocked for credential safety") from exc
        raise ProviderError(f"Provider returned HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise ProviderError(f"Provider connection failed: {exc.reason}") from exc
    except json.JSONDecodeError as exc:
        raise ProviderError("Provider returned invalid JSON") from exc


def _key_for(provider: dict[str, Any]) -> str | None:
    """Return an API key, or None for explicitly unauthenticated local endpoints."""
    if any(name in provider for name in ("api_key", "api_key_value", "access_token", "secret_key")):
        raise ProviderError("Do not store credentials in provider config; use an environment variable name")
    if provider.get("auth") == "none":
        return None
    env_name = provider.get("api_key_env")
    if not env_name:
        raise ProviderError("Provider config is missing api_key_env (or set auth='none' for a local endpoint)")
    value = os.environ.get(str(env_name), "").strip()
    if not value:
        raise ProviderError(f"Missing API key environment variable: {env_name}")
    return value


def _normalize_messages(system: str, messages: list[dict[str, str]]) -> list[dict[str, str]]:
    return [{"role": "system", "content": system}, *messages]


def complete(provider: dict[str, Any], model: str, system: str, messages: list[dict[str, str]], *, timeout: int = 180, max_tokens: int = 5000, temperature: float = 0.2) -> Completion:
    """Call an OpenAI-compatible Chat Completions or Anthropic Messages endpoint."""
    protocol = provider.get("protocol", "openai_chat_completions")
    base_url = str(provider.get("base_url", "")).rstrip("/")
    if not base_url:
        raise ProviderError("Provider config is missing base_url")
    api_key = _key_for(provider)
    _validate_endpoint(base_url, str(provider.get("auth", "api_key")))
    if isinstance(timeout, bool) or not isinstance(timeout, int) or not (1 <= timeout <= MAX_TIMEOUT_SECONDS):
        raise ProviderError(f"timeout must be an integer from 1 to {MAX_TIMEOUT_SECONDS} seconds")
    if isinstance(max_tokens, bool) or not isinstance(max_tokens, int) or not (1 <= max_tokens <= MAX_TOKENS):
        raise ProviderError(f"max_tokens must be an integer from 1 to {MAX_TOKENS}")
    if isinstance(temperature, bool) or not isinstance(temperature, (int, float)) or not math.isfinite(float(temperature)) or not (0 <= temperature <= 2):
        raise ProviderError("temperature must be a finite number from 0 to 2")

    if protocol == "openai_chat_completions":
        url = base_url if base_url.endswith("/chat/completions") else f"{base_url}/chat/completions"
        payload: dict[str, Any] = {
            "model": model,
            "messages": _normalize_messages(system, messages),
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if provider.get("extra_body"):
            payload.update(provider["extra_body"])
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        result = _post_json(url, headers, payload, timeout, (api_key,) if api_key else ())
        try:
            content = result["choices"][0]["message"]["content"]
            if isinstance(content, list):
                content = "\n".join(str(part.get("text", "")) for part in content if isinstance(part, dict))
            text = str(content or "").strip()
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError("Could not parse OpenAI-compatible completion response") from exc
        return Completion(text, str(result.get("model", model)), result.get("usage", {}), result)

    if protocol == "anthropic_messages":
        if not api_key:
            raise ProviderError("Anthropic Messages API requires an API key")
        if base_url.endswith("/v1/messages"):
            url = base_url
        elif base_url.endswith("/v1"):
            url = f"{base_url}/messages"
        else:
            url = f"{base_url}/v1/messages"
        anthropic_messages = [{"role": m["role"], "content": m["content"]} for m in messages if m.get("role") in ("user", "assistant")]
        payload = {
            "model": model,
            "system": system,
            "messages": anthropic_messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        result = _post_json(url, {
            "x-api-key": api_key,
            "anthropic-version": str(provider.get("anthropic_version", "2023-06-01")),
        }, payload, timeout, (api_key,))
        try:
            text = "\n".join(str(part.get("text", "")) for part in result.get("content", []) if isinstance(part, dict) and part.get("type") == "text").strip()
        except (AttributeError, TypeError) as exc:
            raise ProviderError("Could not parse Anthropic Messages response") from exc
        return Completion(text, str(result.get("model", model)), result.get("usage", {}), result)

    raise ProviderError(f"Unsupported protocol: {protocol}")
