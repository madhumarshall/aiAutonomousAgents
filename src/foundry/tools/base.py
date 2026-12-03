from __future__ import annotations

import time
from abc import ABC, abstractmethod
from typing import Any

from foundry.core.safety import WorkspacePolicy
from foundry.core.types import (
    ApprovalRequired,
    ExecutionStatus,
    ToolContract,
    ToolResult,
    ValidationError,
)


class BaseTool(ABC):
    name = ""
    description = ""
    permissions: tuple = ()
    input_schema: dict[str, Any] = {}
    output_schema: dict[str, Any] = {}
    destructive = False

    def __init__(self, policy: WorkspacePolicy) -> None:
        self.policy = policy

    @property
    def contract(self) -> ToolContract:
        return ToolContract(
            self.name,
            self.description,
            self.permissions,
            self.input_schema,
            self.output_schema,
            self.destructive,
        )

    def run(self, arguments: dict[str, Any]) -> ToolResult:
        started = time.perf_counter()
        try:
            self.validate(arguments)
            self.policy.authorize(self.permissions, self.action(arguments))
            data = self.execute(arguments)
            return ToolResult(
                self.name,
                ExecutionStatus.SUCCEEDED,
                data=data,
                message=self.success_message(arguments),
                duration_ms=round((time.perf_counter() - started) * 1000),
            )
        except ApprovalRequired as exc:
            return ToolResult(
                self.name,
                ExecutionStatus.NEEDS_APPROVAL,
                message=str(exc),
                duration_ms=round((time.perf_counter() - started) * 1000),
                error_type=type(exc).__name__,
            )
        except (ValidationError, OSError, ValueError, TimeoutError) as exc:
            return ToolResult(
                self.name,
                ExecutionStatus.FAILED,
                message=self.policy.redact(str(exc)),
                duration_ms=round((time.perf_counter() - started) * 1000),
                error_type=type(exc).__name__,
            )

    def validate(self, arguments: dict[str, Any]) -> None:
        required = self.input_schema.get("required", ())
        self.policy.validate_tool_input(tuple(required), arguments)

    @abstractmethod
    def execute(self, arguments: dict[str, Any]) -> Any:
        """Execute the validated tool operation."""

    def action(self, arguments: dict[str, Any]) -> str:
        return self.description

    def success_message(self, arguments: dict[str, Any]) -> str:
        return "Completed."
