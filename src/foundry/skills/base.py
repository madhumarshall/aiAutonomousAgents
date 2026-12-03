from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from foundry.tools.registry import ToolRegistry


@dataclass
class SkillContext:
    workspace: Path
    task: str
    project_id: str
    tools: ToolRegistry
    arguments: dict[str, Any] = field(default_factory=dict)
    step_results: dict[str, Any] = field(default_factory=dict)
    memory: Any = None
    skill_registry: Any = None
    recalled_context: dict[str, Any] = field(default_factory=dict)


class ExecutableSkill(ABC):
    name = ""
    purpose = ""
    required_inputs: tuple[str, ...] = ()
    dependencies: tuple[str, ...] = ()

    @abstractmethod
    def execute(self, context: SkillContext) -> dict[str, Any]:
        """Execute the skill procedure and return structured output."""

    def activate(self, context: SkillContext) -> bool:
        return True

    def recover(self, error: Exception, context: SkillContext) -> dict[str, Any] | None:
        return None
