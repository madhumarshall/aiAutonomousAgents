from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from foundry.core.types import ProviderConfigurationError  # noqa: E402
from foundry.memory import SQLiteStateStore  # noqa: E402
from foundry.models import (  # noqa: E402
    ModelProvider,
    ModelRequest,
    ModelResponse,
    ProviderConfig,
    Usage,
    create_provider,
    register_provider,
)
from foundry.models.providers import (  # noqa: E402
    AnthropicProvider,
    GeminiProvider,
    GroqProvider,
    HuggingFaceProvider,
    OllamaProvider,
    OpenAIProvider,
)


class _Response:
    def __init__(self, value: object) -> None:
        self.value = value

    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *_: object) -> None:
        return None

    def read(self) -> bytes:
        return json.dumps(self.value).encode()


def _config(name: str, **kwargs: object) -> ProviderConfig:
    values: dict[str, object] = {
        "provider": name,
        "model": "test-model",
        "base_url": "https://models.example",
        "api_key": None if name == "ollama" else "test-key",
        "timeout_seconds": 5,
        "max_retries": 0,
        "retry_backoff_seconds": 0,
        "context_char_limit": 100,
    }
    values.update(kwargs)
    return ProviderConfig(**values)


class FakeProvider(ModelProvider):
    name = "fake"

    def complete(self, request: ModelRequest) -> ModelResponse:
        return ModelResponse(
            text="fake-response",
            usage=Usage(2, 3),
            provider=self.name,
            model=request.model or self.config.model,
        )


class ProviderTests(unittest.TestCase):
    def test_file_configuration_selects_provider_without_storing_keys(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "providers.json"
            path.write_text(
                json.dumps(
                    {
                        "provider": "ollama",
                        "providers": {
                            "ollama": {
                                "model": "local-model",
                                "base_url": "http://localhost:11434",
                                "api_key_env": None,
                            }
                        },
                    }
                ),
                encoding="utf-8",
            )
            config = ProviderConfig.from_file(path, environ={})
        self.assertEqual("ollama", config.provider)
        self.assertEqual("local-model", config.model)
        self.assertIsNone(config.api_key)

    def test_environment_config_and_explicit_credential_error(self) -> None:
        with patch.dict(
            os.environ,
            {
                "FOUNDRY_PROVIDER": "anthropic",
                "ANTHROPIC_MODEL": "custom-claude",
                "ANTHROPIC_API_KEY": "secret",
                "FOUNDRY_CONTEXT_CHAR_LIMIT": "42",
            },
            clear=True,
        ):
            config = ProviderConfig.from_env()

        self.assertEqual("anthropic", config.provider)
        self.assertEqual("custom-claude", config.model)
        self.assertEqual(42, config.context_char_limit)
        self.assertEqual("secret", config.require_api_key())
        with self.assertRaises(ProviderConfigurationError):
            OpenAIProvider(ProviderConfig.from_env("openai", {}))

    @patch("foundry.models.providers.urllib.request.urlopen")
    def test_openai_request_usage_and_context_limit(self, urlopen: object) -> None:
        urlopen.return_value = _Response(
            {
                "model": "returned-model",
                "choices": [
                    {
                        "message": {"content": "answer"},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {
                    "prompt_tokens": 11,
                    "completion_tokens": 4,
                    "total_tokens": 15,
                },
            }
        )
        provider = OpenAIProvider(_config("openai", context_char_limit=12))
        response = provider.complete(
            ModelRequest(
                messages=[
                    {"role": "user", "content": "discarded"},
                    {"role": "assistant", "content": "latest text"},
                ]
            )
        )
        request = urlopen.call_args.args[0]
        payload = json.loads(request.data.decode())

        self.assertEqual("answer", response.text)
        self.assertEqual(Usage(11, 4, 15), response.usage)
        self.assertEqual("Bearer test-key", request.headers["Authorization"])
        self.assertEqual("latest text", payload["messages"][-1]["content"])
        self.assertNotIn("discarded", json.dumps(payload["messages"]))

    @patch("foundry.models.providers.time.sleep")
    @patch("foundry.models.providers.urllib.request.urlopen")
    def test_retries_transient_failures(
        self, urlopen: object, sleep: object
    ) -> None:
        urlopen.side_effect = [
            urllib.error.URLError("unavailable"),
            _Response(
                {
                    "choices": [
                        {
                            "message": {"content": "recovered"},
                            "finish_reason": "stop",
                        }
                    ]
                }
            ),
        ]
        response = OpenAIProvider(
            _config("openai", max_retries=1, retry_backoff_seconds=0.25)
        ).complete(ModelRequest(messages=[{"role": "user", "content": "hi"}]))

        self.assertEqual("recovered", response.text)
        sleep.assert_called_once_with(0.25)

    def test_all_adapter_payload_and_response_shapes(self) -> None:
        request = ModelRequest(
            messages=[{"role": "user", "content": "hello"}],
            system="system",
            temperature=0.2,
            max_output_tokens=20,
        )
        cases = [
            (
                AnthropicProvider(_config("anthropic")),
                {
                    "content": [{"type": "text", "text": "anthropic"}],
                    "usage": {"input_tokens": 4, "output_tokens": 2},
                },
                "anthropic",
            ),
            (
                GeminiProvider(_config("gemini")),
                {
                    "candidates": [
                        {
                            "content": {"parts": [{"text": "gemini"}]},
                            "finishReason": "STOP",
                        }
                    ],
                    "usageMetadata": {
                        "promptTokenCount": 4,
                        "candidatesTokenCount": 2,
                        "totalTokenCount": 6,
                    },
                },
                "gemini",
            ),
            (
                GroqProvider(_config("groq")),
                {
                    "choices": [
                        {"message": {"content": "groq"}, "finish_reason": "stop"}
                    ],
                    "usage": {
                        "prompt_tokens": 4,
                        "completion_tokens": 2,
                    },
                },
                "groq",
            ),
            (
                HuggingFaceProvider(_config("huggingface")),
                [{"generated_text": "huggingface"}],
                "huggingface",
            ),
            (
                OllamaProvider(_config("ollama")),
                {
                    "message": {"content": "ollama"},
                    "prompt_eval_count": 4,
                    "eval_count": 2,
                },
                "ollama",
            ),
        ]

        for provider, raw, text in cases:
            with self.subTest(provider=provider.name):
                payload = provider.build_payload(request)
                response = provider.parse_response(raw, request)
                self.assertEqual(text, response.text)
                self.assertEqual(
                    0 if text == "huggingface" else 4,
                    response.usage.input_tokens,
                )
                self.assertTrue(payload)
                self.assertIn("models.example", provider.endpoint(request))

    def test_registered_fake_provider_switches_without_orchestrator_change(self) -> None:
        register_provider("fake", FakeProvider)
        with patch.dict(
            os.environ,
            {"FOUNDRY_PROVIDER": "fake", "FOUNDRY_MODEL": "fake-1"},
            clear=True,
        ):
            provider = create_provider()
        response = provider.complete(
            ModelRequest(messages=[{"role": "user", "content": "hello"}])
        )

        self.assertEqual("fake-1", response.model)
        self.assertEqual("fake-response", response.text)


class SQLiteStateStoreTests(unittest.TestCase):
    def test_persists_all_runtime_state_and_scopes_projects(self) -> None:
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as directory:
            database = Path(directory) / "state.sqlite3"
            with SQLiteStateStore(database, "project-a") as state:
                message_id = state.append_message(
                    "user", "Build a service", {"api_key": "do-not-store"}
                )
                entry_id = state.add_task_entry("task-1", "next", "Design API")
                state.put_knowledge("database", "PostgreSQL")
                state.record_step("task-1", 1, "discover", "succeeded", "done")
                history_id = state.record_history(
                    "complete", "task", "task-1", "succeeded"
                )

                self.assertGreater(message_id, 0)
                self.assertGreater(entry_id, 0)
                self.assertGreater(history_id, 0)
                self.assertEqual("[REDACTED]", state.conversation()[0]["metadata"]["api_key"])
                self.assertEqual("Design API", state.task_entries()[0]["content"])
                self.assertEqual("PostgreSQL", state.get_knowledge("database")["value"])
                self.assertEqual("discover", state.steps("task-1")[0]["name"])
                self.assertEqual("complete", state.history()[0]["action"])

            with SQLiteStateStore(database, "project-b") as other:
                self.assertEqual([], other.conversation())
                self.assertEqual([], other.task_entries())
                self.assertEqual([], other.knowledge())
                self.assertEqual([], other.steps("task-1"))
                self.assertEqual([], other.history())

    def test_context_limit_updates_short_term_entries_and_rejects_secrets(self) -> None:
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as directory:
            with SQLiteStateStore(Path(directory) / "state.db", "project") as state:
                state.append_message("user", "old")
                state.append_message("assistant", "newer")
                recent = state.conversation(limit=1)
                bounded = state.conversation(max_chars=4)
                entry_id = state.add_task_entry("task", "todo", "work")
                changed = state.update_task_entry_status(entry_id, "done")

                self.assertEqual("newer", recent[0]["content"])
                self.assertEqual("ewer", bounded[0]["content"])
                self.assertTrue(changed)
                self.assertEqual("done", state.task_entries()[0]["status"])
                with self.assertRaisesRegex(ValueError, "credential"):
                    state.put_knowledge("credentials", "sk-12345678901234567890")


if __name__ == "__main__":
    unittest.main()
