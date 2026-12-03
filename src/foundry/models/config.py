from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Mapping

from foundry.core.types import ProviderConfigurationError


_DEFAULTS: dict[str, tuple[str, str | None, str | None]] = {
    "openai": ("gpt-4.1-mini", "https://api.openai.com/v1", "OPENAI_API_KEY"),
    "anthropic": (
        "claude-sonnet-4-5",
        "https://api.anthropic.com/v1",
        "ANTHROPIC_API_KEY",
    ),
    "gemini": (
        "gemini-2.0-flash",
        "https://generativelanguage.googleapis.com/v1beta",
        "GEMINI_API_KEY",
    ),
    "groq": (
        "llama-3.3-70b-versatile",
        "https://api.groq.com/openai/v1",
        "GROQ_API_KEY",
    ),
    "huggingface": (
        "meta-llama/Llama-3.1-8B-Instruct",
        "https://api-inference.huggingface.co",
        "HUGGINGFACE_API_KEY",
    ),
    "ollama": ("llama3.2", "http://localhost:11434", None),
}


@dataclass(frozen=True)
class ProviderConfig:
    """Central configuration resolved from environment variables."""

    provider: str
    model: str
    base_url: str
    api_key: str | None = field(default=None, repr=False)
    timeout_seconds: float = 30.0
    max_retries: int = 2
    retry_backoff_seconds: float = 0.5
    context_char_limit: int = 100_000
    anthropic_version: str = "2023-06-01"

    def require_api_key(self) -> str:
        if not self.api_key:
            key_name = (
                _DEFAULTS.get(self.provider, (None, None, None))[2] or "credentials"
            )
            raise ProviderConfigurationError(
                f"{self.provider} requires the {key_name} environment variable"
            )
        return self.api_key

    @classmethod
    def from_env(
        cls,
        provider: str | None = None,
        environ: Mapping[str, str] | None = None,
        *,
        allow_custom: bool = False,
    ) -> ProviderConfig:
        env = os.environ if environ is None else environ
        selected = (provider or env.get("FOUNDRY_PROVIDER") or "openai").lower()
        if selected == "google":
            selected = "gemini"
        if selected == "hf":
            selected = "huggingface"
        if selected not in _DEFAULTS:
            if not allow_custom:
                names = ", ".join(sorted(_DEFAULTS))
                raise ProviderConfigurationError(
                    f"unknown provider {selected!r}; expected one of: {names}"
                )
            default_model = env.get("FOUNDRY_MODEL") or "default"
            default_url = env.get("FOUNDRY_BASE_URL", "")
            key_name = None
        else:
            default_model, default_url, key_name = _DEFAULTS[selected]

        prefix = selected.upper()
        api_key = env.get(f"{prefix}_API_KEY")
        if selected == "gemini":
            api_key = api_key or env.get("GOOGLE_API_KEY")
        elif selected == "huggingface":
            api_key = api_key or env.get("HF_TOKEN")
        api_key = env.get("FOUNDRY_API_KEY") or api_key

        return cls(
            provider=selected,
            model=env.get(f"{prefix}_MODEL")
            or env.get("FOUNDRY_MODEL")
            or default_model,
            base_url=(
                env.get(f"{prefix}_BASE_URL")
                or env.get("FOUNDRY_BASE_URL")
                or default_url
            ).rstrip("/"),
            api_key=api_key,
            timeout_seconds=_positive_float(env, "FOUNDRY_TIMEOUT_SECONDS", 30.0),
            max_retries=_nonnegative_int(env, "FOUNDRY_MAX_RETRIES", 2),
            retry_backoff_seconds=_positive_float(
                env, "FOUNDRY_RETRY_BACKOFF_SECONDS", 0.5, allow_zero=True
            ),
            context_char_limit=_positive_int(
                env, "FOUNDRY_CONTEXT_CHAR_LIMIT", 100_000
            ),
            anthropic_version=env.get("ANTHROPIC_VERSION", "2023-06-01"),
        )

    @classmethod
    def from_file(
        cls,
        path: str | Path,
        provider: str | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> ProviderConfig:
        config_path = Path(path)
        try:
            data = json.loads(config_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ProviderConfigurationError(
                f"unable to read provider configuration: {config_path}"
            ) from exc
        selected = (provider or data.get("provider") or "openai").lower()
        base = cls.from_env(selected, environ)
        provider_data = data.get("providers", {}).get(selected, {})
        common = dict(data)
        common.pop("providers", None)
        values = {**common, **provider_data}
        env = os.environ if environ is None else environ
        api_key_env = str(
            values.get("api_key_env")
            or (_DEFAULTS.get(selected, (None, None, None))[2] or "")
        )
        api_key = env.get(api_key_env) if api_key_env else None
        return replace(
            base,
            provider=selected,
            model=str(values.get("model") or base.model),
            base_url=str(values.get("base_url") or base.base_url).rstrip("/"),
            api_key=api_key or env.get("FOUNDRY_API_KEY"),
            timeout_seconds=float(
                values.get("timeout_seconds", base.timeout_seconds)
            ),
            max_retries=int(values.get("max_retries", base.max_retries)),
            retry_backoff_seconds=float(
                values.get("retry_backoff_seconds", base.retry_backoff_seconds)
            ),
            context_char_limit=int(
                values.get("context_char_limit", base.context_char_limit)
            ),
            anthropic_version=str(
                values.get("anthropic_version", base.anthropic_version)
            ),
        )


def _positive_float(
    env: Mapping[str, str],
    name: str,
    default: float,
    *,
    allow_zero: bool = False,
) -> float:
    try:
        value = float(env.get(name, str(default)))
    except ValueError as exc:
        raise ProviderConfigurationError(f"{name} must be a number") from exc
    if value < 0 or (value == 0 and not allow_zero):
        qualifier = "non-negative" if allow_zero else "positive"
        raise ProviderConfigurationError(f"{name} must be {qualifier}")
    return value


def _positive_int(env: Mapping[str, str], name: str, default: int) -> int:
    try:
        value = int(env.get(name, str(default)))
    except ValueError as exc:
        raise ProviderConfigurationError(f"{name} must be an integer") from exc
    if value <= 0:
        raise ProviderConfigurationError(f"{name} must be positive")
    return value


def _nonnegative_int(env: Mapping[str, str], name: str, default: int) -> int:
    try:
        value = int(env.get(name, str(default)))
    except ValueError as exc:
        raise ProviderConfigurationError(f"{name} must be an integer") from exc
    if value < 0:
        raise ProviderConfigurationError(f"{name} must be non-negative")
    return value
