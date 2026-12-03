from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class Permission(str, Enum):
    READ = "read"
    WRITE = "write"
    COMMAND = "command"
    NETWORK = "network"
    EXTERNAL_WRITE = "external-write"


class ExecutionStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    RECOVERED = "recovered"
    FAILED = "failed"
    BLOCKED = "blocked"
    NEEDS_APPROVAL = "needs-approval"
    SKIPPED = "skipped"


@dataclass(frozen=True)
class ToolContract:
    id: str
    description: str
    permissions: tuple[Permission, ...]
    input_schema: dict[str, Any]
    output_schema: dict[str, Any]
    destructive: bool = False

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["permissions"] = [permission.value for permission in self.permissions]
        return data


@dataclass
class ToolResult:
    tool: str
    status: ExecutionStatus
    data: Any = None
    message: str = ""
    duration_ms: int = 0
    error_type: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "tool": self.tool,
            "status": self.status.value,
            "data": self.data,
            "message": self.message,
            "duration_ms": self.duration_ms,
            "error_type": self.error_type,
        }


@dataclass
class PlanStep:
    id: str
    agent: str
    skill: str
    tool: str
    description: str
    arguments: dict[str, Any] = field(default_factory=dict)
    dependencies: tuple[str, ...] = ()
    parallel_group: str | None = None
    requires_approval: bool = False
    continue_on_dependency_failure: bool = False
    status: ExecutionStatus = ExecutionStatus.PENDING
    result: ToolResult | None = None

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["status"] = self.status.value
        data["result"] = self.result.to_dict() if self.result else None
        return data


@dataclass
class ExecutionPlan:
    project_id: str
    goal: str
    selected_skills: tuple[str, ...]
    steps: list[PlanStep]
    assumptions: list[str] = field(default_factory=list)
    status: ExecutionStatus = ExecutionStatus.PENDING

    def to_dict(self) -> dict[str, Any]:
        return {
            "project_id": self.project_id,
            "goal": self.goal,
            "selected_skills": list(self.selected_skills),
            "steps": [step.to_dict() for step in self.steps],
            "assumptions": self.assumptions,
            "status": self.status.value,
        }


class FoundryError(Exception):
    """Base runtime error."""


class ValidationError(FoundryError):
    """Tool or model input validation failed."""


class ApprovalRequired(FoundryError):
    """The current authorization does not permit the operation."""

    def __init__(self, permission: Permission, action: str) -> None:
        super().__init__(f"Approval required for {permission.value}: {action}")
        self.permission = permission
        self.action = action


class ProviderConfigurationError(FoundryError):
    """The selected model provider is unavailable or not configured."""


class ProviderError(FoundryError):
    """A provider request failed."""
