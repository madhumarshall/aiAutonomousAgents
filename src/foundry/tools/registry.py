from __future__ import annotations

from pathlib import Path
from typing import Any

from foundry.core.safety import WorkspacePolicy
from foundry.core.types import ToolResult, ValidationError
from foundry.tools.commands import (
    CommandTool,
    GitTool,
    GradleTool,
    JavaAnalysisTool,
    JavaFixTool,
    MavenTool,
    RunScriptTool,
)
from foundry.tools.data import DataProcessTool, HttpRequestTool
from foundry.tools.filesystem import (
    ComparePathsTool,
    CopyPathTool,
    CreateStructureTool,
    FindFilesTool,
    GenerateReportTool,
    ListDirectoryTool,
    MoveOrRenameTool,
    ReadFileTool,
    RenamePathTool,
    SearchContentTool,
    WriteFileTool,
)


class ToolRegistry:
    def __init__(self, policy: WorkspacePolicy) -> None:
        classes = (
            ListDirectoryTool,
            ReadFileTool,
            WriteFileTool,
            SearchContentTool,
            FindFilesTool,
            CopyPathTool,
            MoveOrRenameTool,
            RenamePathTool,
            ComparePathsTool,
            CreateStructureTool,
            CommandTool,
            RunScriptTool,
            GitTool,
            MavenTool,
            GradleTool,
            JavaAnalysisTool,
            JavaFixTool,
            HttpRequestTool,
            DataProcessTool,
            GenerateReportTool,
        )
        self.items = {tool.name: tool for tool in (cls(policy) for cls in classes)}

    def get(self, name: str) -> Any:
        try:
            return self.items[name]
        except KeyError as exc:
            raise ValidationError(f"Unknown tool: {name}") from exc

    def list(self) -> list[dict[str, Any]]:
        return [tool.contract.to_dict() for tool in self.items.values()]

    def execute(self, name: str, arguments: dict[str, Any]) -> ToolResult:
        return self.get(name).run(arguments)
