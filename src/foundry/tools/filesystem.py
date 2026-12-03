from __future__ import annotations

import filecmp
import json
import shutil
from pathlib import Path
from typing import Any

from foundry.core.types import Permission, ValidationError
from foundry.tools.base import BaseTool

MAX_READ_BYTES = 5 * 1024 * 1024


class ListDirectoryTool(BaseTool):
    name = "filesystem.list"
    description = "List a workspace directory without loading file contents."
    permissions = (Permission.READ,)
    input_schema = {
        "type": "object",
        "required": ["path"],
        "properties": {"path": {"type": "string"}, "recursive": {"type": "boolean"}},
    }
    output_schema = {"type": "array"}

    def execute(self, arguments: dict[str, Any]) -> Any:
        root = self.policy.resolve_read(str(arguments["path"]))
        if not root.is_dir():
            raise ValidationError(f"Not a directory: {root}")
        recursive = bool(arguments.get("recursive", False))
        paths = root.rglob("*") if recursive else root.iterdir()
        return [
            {
                "path": str(path.relative_to(self.policy.workspace)),
                "type": "directory" if path.is_dir() else "file",
                "size": path.stat().st_size if path.is_file() else None,
            }
            for path in sorted(paths)
            if ".git" not in path.parts
            and ".venv" not in path.parts
            and "__pycache__" not in path.parts
        ]


class ReadFileTool(BaseTool):
    name = "filesystem.read"
    description = "Read a bounded workspace file."
    permissions = (Permission.READ,)
    input_schema = {
        "type": "object",
        "required": ["path"],
        "properties": {"path": {"type": "string"}, "max_bytes": {"type": "integer"}},
    }
    output_schema = {"type": "object"}

    def execute(self, arguments: dict[str, Any]) -> Any:
        path = self.policy.resolve_read(str(arguments["path"]))
        if not path.is_file():
            raise ValidationError(f"Not a file: {path}")
        limit = min(int(arguments.get("max_bytes", MAX_READ_BYTES)), MAX_READ_BYTES)
        data = path.read_bytes()
        if len(data) > limit:
            data = data[:limit]
            truncated = True
        else:
            truncated = False
        text = data.decode("utf-8", errors="replace")
        return {
            "path": str(path.relative_to(self.policy.workspace)),
            "content": self.policy.redact(text),
            "bytes": len(data),
            "truncated": truncated,
        }


class WriteFileTool(BaseTool):
    name = "filesystem.write"
    description = "Create or overwrite a workspace file."
    permissions = (Permission.WRITE,)
    input_schema = {
        "type": "object",
        "required": ["path", "content"],
        "properties": {
            "path": {"type": "string"},
            "content": {"type": "string"},
            "overwrite": {"type": "boolean"},
        },
    }
    output_schema = {"type": "object"}
    destructive = True

    def validate(self, arguments: dict[str, Any]) -> None:
        super().validate(arguments)
        if not isinstance(arguments["content"], str):
            raise ValidationError("content must be a string")

    def execute(self, arguments: dict[str, Any]) -> Any:
        path = self.policy.resolve_path(str(arguments["path"]))
        if path.exists() and not bool(arguments.get("overwrite", False)):
            raise ValidationError(f"Refusing to overwrite existing file: {path}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(arguments["content"], encoding="utf-8")
        return {"path": str(path.relative_to(self.policy.workspace)), "bytes": path.stat().st_size}


class SearchContentTool(BaseTool):
    name = "filesystem.search"
    description = "Search text content inside bounded workspace files."
    permissions = (Permission.READ,)
    input_schema = {
        "type": "object",
        "required": ["path", "query"],
        "properties": {
            "path": {"type": "string"},
            "query": {"type": "string"},
            "glob": {"type": "string"},
            "max_results": {"type": "integer"},
        },
    }
    output_schema = {"type": "array"}

    def execute(self, arguments: dict[str, Any]) -> Any:
        root = self.policy.resolve_read(str(arguments["path"]))
        query = str(arguments["query"])
        pattern = str(arguments.get("glob", "**/*"))
        limit = min(int(arguments.get("max_results", 100)), 1000)
        paths = [root] if root.is_file() else list(root.glob(pattern))
        matches = []
        for path in paths:
            if not path.is_file() or path.stat().st_size > MAX_READ_BYTES:
                continue
            try:
                lines = path.read_text(encoding="utf-8").splitlines()
            except UnicodeDecodeError:
                continue
            for line_number, line in enumerate(lines, 1):
                if query in line:
                    matches.append(
                        {
                            "path": str(path.relative_to(self.policy.workspace)),
                            "line": line_number,
                            "content": self.policy.redact(line[:500]),
                        }
                    )
                    if len(matches) >= limit:
                        return matches
        return matches


class FindFilesTool(BaseTool):
    name = "filesystem.find"
    description = "Find workspace files by glob pattern."
    permissions = (Permission.READ,)
    input_schema = {
        "type": "object",
        "required": ["path", "glob"],
        "properties": {"path": {"type": "string"}, "glob": {"type": "string"}},
    }
    output_schema = {"type": "array"}

    def execute(self, arguments: dict[str, Any]) -> Any:
        root = self.policy.resolve_read(str(arguments["path"]))
        return [
            str(path.relative_to(self.policy.workspace))
            for path in sorted(root.glob(str(arguments["glob"])))
            if path.is_file()
        ]


class CopyPathTool(BaseTool):
    name = "filesystem.copy"
    description = "Copy a workspace file or directory."
    permissions = (Permission.READ, Permission.WRITE)
    input_schema = {
        "type": "object",
        "required": ["source", "target"],
        "properties": {"source": {"type": "string"}, "target": {"type": "string"}},
    }
    output_schema = {"type": "object"}

    def execute(self, arguments: dict[str, Any]) -> Any:
        source = self.policy.resolve_read(str(arguments["source"]))
        target = self.policy.resolve_path(str(arguments["target"]))
        if target.exists():
            raise ValidationError(f"Target already exists: {target}")
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            shutil.copytree(source, target)
        else:
            shutil.copy2(source, target)
        return {"source": str(source), "target": str(target)}


class MoveOrRenameTool(BaseTool):
    name = "filesystem.move"
    description = "Move or rename a workspace path."
    permissions = (Permission.READ, Permission.WRITE)
    input_schema = {
        "type": "object",
        "required": ["source", "target"],
        "properties": {"source": {"type": "string"}, "target": {"type": "string"}},
    }
    output_schema = {"type": "object"}
    destructive = True

    def execute(self, arguments: dict[str, Any]) -> Any:
        source = self.policy.resolve_read(str(arguments["source"]))
        target = self.policy.resolve_path(str(arguments["target"]))
        if target.exists():
            raise ValidationError(f"Target already exists: {target}")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source), str(target))
        return {"source": str(source), "target": str(target)}


class RenamePathTool(MoveOrRenameTool):
    name = "filesystem.rename"
    description = "Rename a workspace path without crossing the workspace boundary."


class ComparePathsTool(BaseTool):
    name = "filesystem.compare"
    description = "Compare two workspace files or directories."
    permissions = (Permission.READ,)
    input_schema = {
        "type": "object",
        "required": ["left", "right"],
        "properties": {"left": {"type": "string"}, "right": {"type": "string"}},
    }
    output_schema = {"type": "object"}

    def execute(self, arguments: dict[str, Any]) -> Any:
        left = self.policy.resolve_read(str(arguments["left"]))
        right = self.policy.resolve_read(str(arguments["right"]))
        if left.is_file() and right.is_file():
            return {"same": filecmp.cmp(left, right, shallow=False), "type": "file"}
        if left.is_dir() and right.is_dir():
            report = filecmp.dircmp(left, right)
            return {
                "same": not report.left_only and not report.right_only and not report.diff_files,
                "left_only": report.left_only,
                "right_only": report.right_only,
                "different": report.diff_files,
                "type": "directory",
            }
        raise ValidationError("Paths must both be files or both be directories")


class CreateStructureTool(BaseTool):
    name = "filesystem.structure"
    description = "Create directories and optional seed files in the workspace."
    permissions = (Permission.WRITE,)
    input_schema = {
        "type": "object",
        "required": ["directories"],
        "properties": {
            "directories": {"type": "array"},
            "files": {"type": "object"},
        },
    }
    output_schema = {"type": "object"}

    def execute(self, arguments: dict[str, Any]) -> Any:
        created = []
        for value in arguments["directories"]:
            path = self.policy.resolve_path(str(value))
            path.mkdir(parents=True, exist_ok=True)
            created.append(str(path.relative_to(self.policy.workspace)))
        files = {}
        for name, content in arguments.get("files", {}).items():
            path = self.policy.resolve_path(str(name))
            if path.exists():
                raise ValidationError(f"Refusing to overwrite existing file: {path}")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(str(content), encoding="utf-8")
            files[name] = len(str(content).encode("utf-8"))
        return {"directories": created, "files": files}


class GenerateReportTool(WriteFileTool):
    name = "report.generate"
    description = "Generate a Markdown execution report."
    input_schema = {
        "type": "object",
        "required": ["path", "title", "sections"],
        "properties": {
            "path": {"type": "string"},
            "title": {"type": "string"},
            "sections": {"type": "object"},
            "overwrite": {"type": "boolean"},
        },
    }

    def validate(self, arguments: dict[str, Any]) -> None:
        self.policy.validate_tool_input(("path", "title", "sections"), arguments)
        if not isinstance(arguments["sections"], dict):
            raise ValidationError("sections must be an object")

    def execute(self, arguments: dict[str, Any]) -> Any:
        lines = [f"# {arguments['title']}", ""]
        for heading, content in arguments["sections"].items():
            lines.extend([f"## {heading}", "", self._render(content), ""])
        return super().execute(
            {
                "path": arguments["path"],
                "content": "\n".join(lines),
                "overwrite": arguments.get("overwrite", False),
            }
        )

    @staticmethod
    def _render(value: Any) -> str:
        if isinstance(value, str):
            return value
        return json.dumps(value, indent=2, ensure_ascii=False)
