from __future__ import annotations

import json
import os
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
from abc import ABC, abstractmethod
from dataclasses import replace
from typing import Any, Mapping

from foundry.core.types import ProviderConfigurationError, ProviderError
from foundry.models.config import ProviderConfig
from foundry.models.types import ModelRequest, ModelResponse, Usage


class ModelProvider(ABC):
    """Provider boundary used by the rest of the runtime."""

    name: str

    def __init__(self, config: ProviderConfig) -> None:
        self.config = config

    @abstractmethod
    def complete(self, request: ModelRequest) -> ModelResponse:
        """Complete a model request."""


class HTTPJSONProvider(ModelProvider):
    """Shared urllib JSON transport with retry and context limiting."""

    name = "base"
    credential_required = True

    def __init__(self, config: ProviderConfig) -> None:
        super().__init__(config)
        if self.credential_required:
            config.require_api_key()

    def complete(self, request: ModelRequest) -> ModelResponse:
        bounded = _limit_context(request, self.config.context_char_limit)
        payload = self.build_payload(bounded)
        raw = self._request_json(
            self.endpoint(bounded), payload, self.headers(self.config.require_api_key())
            if self.credential_required else self.headers()
        )
        return self.parse_response(raw, bounded)

    @abstractmethod
    def endpoint(self, request: ModelRequest) -> str:
        raise NotImplementedError

    @abstractmethod
    def build_payload(self, request: ModelRequest) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def parse_response(self, data: Any, request: ModelRequest) -> ModelResponse:
        raise NotImplementedError

    def headers(self, api_key: str | None = None) -> dict[str, str]:
        return {"Content-Type": "application/json"}

    def _request_json(
        self, url: str, payload: dict[str, Any], headers: dict[str, str]
    ) -> Any:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        last_error: Exception | None = None
        for attempt in range(self.config.max_retries + 1):
            request = urllib.request.Request(
                url, data=body, headers=headers, method="POST"
            )
            try:
                with urllib.request.urlopen(
                    request, timeout=self.config.timeout_seconds
                ) as response:
                    decoded = response.read().decode("utf-8")
                data = json.loads(decoded) if decoded else {}
                return data
            except urllib.error.HTTPError as exc:
                detail = _http_error_detail(exc)
                last_error = ProviderError(
                    f"{self.name} request failed with HTTP {exc.code}: {detail}"
                )
                if exc.code not in {408, 429} and exc.code < 500:
                    raise last_error from exc
            except (urllib.error.URLError, TimeoutError, socket.timeout, OSError) as exc:
                last_error = ProviderError(f"{self.name} network request failed: {exc}")
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ProviderError(f"{self.name} returned invalid JSON") from exc

            if attempt < self.config.max_retries:
                time.sleep(self.config.retry_backoff_seconds * (2**attempt))
        assert last_error is not None
        raise last_error


class OpenAIProvider(HTTPJSONProvider):
    name = "openai"

    def endpoint(self, request: ModelRequest) -> str:
        return f"{self.config.base_url}/chat/completions"

    def headers(self, api_key: str | None = None) -> dict[str, str]:
        return {
            **super().headers(api_key),
            "Authorization": f"Bearer {api_key}",
        }

    def headers(self, api_key: str | None = None) -> dict[str, str]:
        return {
            "Content-Type": "application/json",
            "Authorization": "Bearer " + (api_key or ""),
        }

    def build_payload(self, request: ModelRequest) -> dict[str, Any]:
        messages: list[dict[str, str]] = [
            dict(message) for message in request.messages
        ]
        if request.system:
            messages.insert(0, {"role": "system", "content": request.system})
        payload: dict[str, Any] = {
            "model": request.model or self.config.model,
            "messages": messages,
        }
        if request.temperature is not None:
            payload["temperature"] = request.temperature
        if request.max_output_tokens is not None:
            payload["max_tokens"] = request.max_output_tokens
        return payload

    def parse_response(
        self, data: Mapping[str, Any], request: ModelRequest
    ) -> ModelResponse:
        try:
            choice = data["choices"][0]
            content = choice["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError("openai response is missing choices.message.content") from exc
        if isinstance(content, list):
            text = "".join(
                str(part.get("text", ""))
                for part in content
                if isinstance(part, Mapping)
            )
        else:
            text = str(content)
        usage = data.get("usage") or {}
        return ModelResponse(
            text=text,
            usage=Usage(
                _int(usage.get("prompt_tokens")),
                _int(usage.get("completion_tokens")),
                _int(usage.get("total_tokens")),
            ),
            provider=self.name,
            model=str(data.get("model") or request.model or self.config.model),
            finish_reason=choice.get("finish_reason"),
            raw=data,
        )


class AnthropicProvider(HTTPJSONProvider):
    name = "anthropic"

    def endpoint(self, request: ModelRequest) -> str:
        return f"{self.config.base_url}/messages"

    def headers(self, api_key: str | None = None) -> dict[str, str]:
        return {
            **super().headers(api_key),
            "x-api-key": api_key or "",
            "anthropic-version": self.config.anthropic_version,
        }

    def build_payload(self, request: ModelRequest) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": request.model or self.config.model,
            "messages": [dict(message) for message in request.messages],
            "max_tokens": request.max_output_tokens or 1024,
        }
        if request.system:
            payload["system"] = request.system
        if request.temperature is not None:
            payload["temperature"] = request.temperature
        return payload

    def parse_response(
        self, data: Mapping[str, Any], request: ModelRequest
    ) -> ModelResponse:
        blocks = data.get("content")
        if not isinstance(blocks, list):
            raise ProviderError("anthropic response is missing content")
        text = "".join(
            str(block.get("text", ""))
            for block in blocks
            if isinstance(block, Mapping) and block.get("type") == "text"
        )
        usage = data.get("usage") or {}
        return ModelResponse(
            text=text,
            usage=Usage(
                _int(usage.get("input_tokens")),
                _int(usage.get("output_tokens")),
                _int(usage.get("input_tokens")) + _int(usage.get("output_tokens")),
            ),
            provider=self.name,
            model=str(data.get("model") or request.model or self.config.model),
            finish_reason=data.get("stop_reason"),
            raw=data,
        )


class GeminiProvider(HTTPJSONProvider):
    name = "gemini"

    def endpoint(self, request: ModelRequest) -> str:
        model = urllib.parse.quote(request.model or self.config.model, safe="")
        query = urllib.parse.urlencode({"key": self.config.require_api_key()})
        return f"{self.config.base_url}/models/{model}:generateContent?{query}"

    def headers(self, api_key: str | None = None) -> dict[str, str]:
        return super().headers(api_key)

    def build_payload(self, request: ModelRequest) -> dict[str, Any]:
        contents = [
            {
                "role": "model" if message["role"] == "assistant" else "user",
                "parts": [{"text": message["content"]}],
            }
            for message in request.messages
        ]
        payload: dict[str, Any] = {"contents": contents}
        if request.system:
            payload["systemInstruction"] = {"parts": [{"text": request.system}]}
        generation: dict[str, Any] = {}
        if request.temperature is not None:
            generation["temperature"] = request.temperature
        if request.max_output_tokens is not None:
            generation["maxOutputTokens"] = request.max_output_tokens
        if generation:
            payload["generationConfig"] = generation
        return payload

    def parse_response(
        self, data: Mapping[str, Any], request: ModelRequest
    ) -> ModelResponse:
        try:
            candidate = data["candidates"][0]
            parts = candidate["content"]["parts"]
            text = "".join(
                str(part.get("text", ""))
                for part in parts
                if isinstance(part, Mapping)
            )
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError("gemini response is missing candidate content") from exc
        usage = data.get("usageMetadata") or {}
        return ModelResponse(
            text=text,
            usage=Usage(
                _int(usage.get("promptTokenCount")),
                _int(usage.get("candidatesTokenCount")),
                _int(usage.get("totalTokenCount")),
            ),
            provider=self.name,
            model=request.model or self.config.model,
            finish_reason=candidate.get("finishReason"),
            raw=data,
        )


class GroqProvider(OpenAIProvider):
    name = "groq"


class HuggingFaceProvider(HTTPJSONProvider):
    name = "huggingface"

    def endpoint(self, request: ModelRequest) -> str:
        model = urllib.parse.quote(request.model or self.config.model, safe="/")
        if self.config.base_url.rstrip("/").endswith("/models"):
            return f"{self.config.base_url}/{model}"
        return f"{self.config.base_url}/models/{model}"

    def headers(self, api_key: str | None = None) -> dict[str, str]:
        return {
            **super().headers(api_key),
            "Authorization": f"Bearer {api_key}",
        }

    def headers(self, api_key: str | None = None) -> dict[str, str]:
        return {
            "Content-Type": "application/json",
            "Authorization": "Bearer " + (api_key or ""),
        }

    def build_payload(self, request: ModelRequest) -> dict[str, Any]:
        lines = []
        if request.system:
            lines.append(f"System: {request.system}")
        lines.extend(f"{message['role'].title()}: {message['content']}" for message in request.messages)
        lines.append("Assistant:")
        parameters: dict[str, Any] = {"return_full_text": False}
        if request.temperature is not None:
            parameters["temperature"] = request.temperature
        if request.max_output_tokens is not None:
            parameters["max_new_tokens"] = request.max_output_tokens
        return {"inputs": "\n".join(lines), "parameters": parameters, "options": {"wait_for_model": True}}

    def parse_response(
        self, data: Any, request: ModelRequest
    ) -> ModelResponse:
        if isinstance(data, Mapping) and "generated_text" in data:
            text = str(data["generated_text"])
        elif isinstance(data, list) and data:
            if not isinstance(data[0], Mapping) or "generated_text" not in data[0]:
                raise ProviderError("huggingface response is missing generated_text")
            text = str(data[0]["generated_text"])
        else:
            raise ProviderError("huggingface response is missing generated_text")
        usage = data.get("usage") if isinstance(data, Mapping) else {}
        usage = usage or {}
        return ModelResponse(
            text=text,
            usage=Usage(
                _int(usage.get("prompt_tokens") or usage.get("input_tokens")),
                _int(usage.get("completion_tokens") or usage.get("output_tokens")),
                _int(usage.get("total_tokens")),
            ),
            provider=self.name,
            model=request.model or self.config.model,
            raw=data,
        )


class OllamaProvider(HTTPJSONProvider):
    name = "ollama"
    credential_required = False

    def endpoint(self, request: ModelRequest) -> str:
        return f"{self.config.base_url}/api/chat"

    def build_payload(self, request: ModelRequest) -> dict[str, Any]:
        messages = [dict(message) for message in request.messages]
        if request.system:
            messages.insert(0, {"role": "system", "content": request.system})
        options: dict[str, Any] = {}
        if request.temperature is not None:
            options["temperature"] = request.temperature
        if request.max_output_tokens is not None:
            options["num_predict"] = request.max_output_tokens
        payload: dict[str, Any] = {
            "model": request.model or self.config.model,
            "messages": messages,
            "stream": False,
        }
        if options:
            payload["options"] = options
        return payload

    def parse_response(
        self, data: Mapping[str, Any], request: ModelRequest
    ) -> ModelResponse:
        message = data.get("message")
        if not isinstance(message, Mapping) or "content" not in message:
            raise ProviderError("ollama response is missing message.content")
        return ModelResponse(
            text=str(message["content"]),
            usage=Usage(
                _int(data.get("prompt_eval_count")),
                _int(data.get("eval_count")),
                _int(data.get("prompt_eval_count")) + _int(data.get("eval_count")),
            ),
            provider=self.name,
            model=str(data.get("model") or request.model or self.config.model),
            finish_reason=data.get("done_reason"),
            raw=data,
        )


_PROVIDERS: dict[str, type[ModelProvider]] = {
    "openai": OpenAIProvider,
    "anthropic": AnthropicProvider,
    "gemini": GeminiProvider,
    "groq": GroqProvider,
    "huggingface": HuggingFaceProvider,
    "ollama": OllamaProvider,
}


def register_provider(name: str, provider_type: type[ModelProvider]) -> None:
    """Register a compatible provider without changing an orchestrator."""
    key = name.lower()
    if not issubclass(provider_type, ModelProvider):
        raise TypeError("provider_type must inherit ModelProvider")
    _PROVIDERS[key] = provider_type


def create_provider(
    provider: str | None = None, **config_overrides: Any
) -> ModelProvider:
    selected = (provider or os.environ.get("FOUNDRY_PROVIDER") or "openai").lower()
    config_path = config_overrides.pop("config_path", None)
    if config_path:
        config = ProviderConfig.from_file(config_path, provider)
    else:
        config = ProviderConfig.from_env(
            provider, allow_custom=selected in _PROVIDERS and selected not in {
                "openai", "anthropic", "gemini", "groq", "huggingface", "ollama"
            }
        )
    if config_overrides:
        config = replace(config, **config_overrides)
    provider_type = _PROVIDERS.get(config.provider)
    if provider_type is None:
        raise ProviderConfigurationError(
            f"no adapter is registered for provider {config.provider!r}"
        )
    return provider_type(config)


def _limit_context(request: ModelRequest, limit: int) -> ModelRequest:
    system = request.system or ""
    if len(system) > limit:
        system = system[:limit]
        limit = 0
    remaining = max(0, limit - len(system))
    messages: list[dict[str, str]] = []
    for message in reversed(request.messages):
        content = message["content"]
        if len(content) > remaining:
            content = content[-remaining:] if remaining else ""
        if content:
            messages.append({"role": message["role"], "content": content})
        remaining -= len(content)
        if remaining <= 0:
            break
    messages.reverse()
    return replace(request, system=system or None, messages=tuple(messages))


def _http_error_detail(error: urllib.error.HTTPError) -> str:
    try:
        body = error.read().decode("utf-8", errors="replace")
        parsed = json.loads(body)
        if isinstance(parsed, Mapping):
            value = parsed.get("error") or parsed.get("message") or parsed.get("detail")
            if isinstance(value, Mapping):
                value = value.get("message") or value
            return str(value)[:500]
        return body[:500]
    except Exception:
        return error.reason if isinstance(error.reason, str) else "provider error"


def _int(value: Any) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0
