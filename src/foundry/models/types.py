from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence


@dataclass(frozen=True)
class Usage:
    """Provider-neutral token accounting."""

    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0

    def __post_init__(self) -> None:
        total = self.total_tokens or self.input_tokens + self.output_tokens
        object.__setattr__(self, "input_tokens", max(0, int(self.input_tokens)))
        object.__setattr__(self, "output_tokens", max(0, int(self.output_tokens)))
        object.__setattr__(self, "total_tokens", max(0, int(total)))


@dataclass(frozen=True)
class ModelRequest:
    """A single provider-neutral model invocation."""

    messages: Sequence[Mapping[str, str]]
    model: str | None = None
    system: str | None = None
    temperature: float | None = None
    max_output_tokens: int | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        normalized: list[dict[str, str]] = []
        for message in self.messages:
            if "role" not in message or "content" not in message:
                raise ValueError("each message requires role and content")
            normalized.append(
                {"role": str(message["role"]), "content": str(message["content"])}
            )
        object.__setattr__(self, "messages", tuple(normalized))


@dataclass(frozen=True)
class ModelResponse:
    """A provider-neutral model result."""

    text: str
    usage: Usage = field(default_factory=Usage)
    provider: str = ""
    model: str = ""
    finish_reason: str | None = None
    raw: Any = field(default_factory=dict, repr=False)
