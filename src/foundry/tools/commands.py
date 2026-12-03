from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from foundry.core.types import ExecutionStatus, Permission, ValidationError
from foundry.tools.base import BaseTool

SAFE_COMMANDS = {
    "git",
    "git.exe",
    "mvn",
    "mvn.cmd",
    "mvnw",
    "mvnw.cmd",
    "gradle",
    "gradle.bat",
    "gradlew",
    "gradlew.bat",
}


class CommandTool(BaseTool):
    name = "command.run"
    description = "Run an allowlisted command without a shell."
    permissions = (
        Permission.COMMAND,
        Permission.WRITE,
        Permission.NETWORK,
        Permission.EXTERNAL_WRITE,
    )
    input_schema = {
        "type": "object",
        "required": ["command"],
        "properties": {
            "command": {"type": "array"},
            "cwd": {"type": "string"},
            "timeout": {"type": "integer"},
        },
    }
    output_schema = {"type": "object"}
    allow_workspace_paths = False

    def validate(self, arguments: dict[str, Any]) -> None:
        super().validate(arguments)
        command = arguments["command"]
        if not isinstance(command, list) or not command or not all(
            isinstance(part, str) for part in command
        ):
            raise ValidationError("command must be a non-empty string array")
        if not self.policy.command_allowed(
            str(command[0]),
            SAFE_COMMANDS,
            workspace_paths=self.allow_workspace_paths,
        ):
            raise ValidationError(f"Command is not allowlisted: {command[0]}")

    def execute(self, arguments: dict[str, Any]) -> Any:
        cwd = self.policy.resolve_read(str(arguments.get("cwd", ".")))
        if not cwd.is_dir():
            raise ValidationError(f"cwd is not a directory: {cwd}")
        timeout = min(max(int(arguments.get("timeout", 120)), 1), 600)
        return self._run(list(arguments["command"]), cwd, timeout)

    def run(self, arguments: dict[str, Any]):  # type: ignore[no-untyped-def]
        result = super().run(arguments)
        if (
            result.status.value == "succeeded"
            and isinstance(result.data, dict)
            and result.data.get("exit_code", 0) != 0
        ):
            result.status = ExecutionStatus.FAILED
            result.message = f"Command exited with status {result.data['exit_code']}."
        return result

    @staticmethod
    def _run(command: list[str], cwd: Path, timeout: int) -> dict[str, Any]:
        environment = {
            key: os.environ[key]
            for key in (
                "PATH",
                "PATHEXT",
                "JAVA_HOME",
                "MAVEN_HOME",
                "GRADLE_HOME",
                "SYSTEMROOT",
                "WINDIR",
                "HOME",
                "USERPROFILE",
                "TMP",
                "TEMP",
            )
            if key in os.environ
        }
        completed = subprocess.run(
            command,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=False,
            env={**environment, "CI": "true"},
            check=False,
        )
        return {
            "command": command,
            "cwd": str(cwd),
            "exit_code": completed.returncode,
            "stdout": completed.stdout[-100000:],
            "stderr": completed.stderr[-100000:],
        }


class RunScriptTool(CommandTool):
    name = "script.run"
    description = "Run a bounded Python, shell, or PowerShell script in the workspace."
    permissions = (
        Permission.COMMAND,
        Permission.WRITE,
        Permission.NETWORK,
        Permission.EXTERNAL_WRITE,
    )
    input_schema = {
        "type": "object",
        "required": ["path"],
        "properties": {
            "path": {"type": "string"},
            "arguments": {"type": "array"},
            "cwd": {"type": "string"},
            "timeout": {"type": "integer"},
        },
    }

    def validate(self, arguments: dict[str, Any]) -> None:
        self.policy.validate_tool_input(("path",), arguments)
        script = self.policy.resolve_read(str(arguments["path"]))
        suffix = script.suffix.lower()
        interpreters = {".py": [sys.executable], ".sh": ["bash"], ".ps1": ["powershell", "-File"]}
        if suffix not in interpreters:
            raise ValidationError("Supported script types are .py, .sh and .ps1")
        command = [*interpreters[suffix], str(script), *arguments.get("arguments", [])]
        arguments["command"] = command
        if not all(isinstance(part, str) for part in command):
            raise ValidationError("script arguments must be strings")

    def execute(self, arguments: dict[str, Any]) -> Any:
        return super().execute(arguments)


class GitTool(CommandTool):
    name = "git.operation"
    description = "Run a read-only or explicitly authorized safe Git operation."
    permissions = (Permission.COMMAND,)
    allowed = {
        "status",
        "diff",
        "log",
        "branch",
        "show",
        "ls-files",
        "rev-parse",
        "remote",
    }

    def validate(self, arguments: dict[str, Any]) -> None:
        self.policy.validate_tool_input(("operation", "cwd"), arguments)
        if arguments["operation"] not in self.allowed:
            raise ValidationError(f"Unsupported Git operation: {arguments['operation']}")
        arguments["command"] = [
            "git",
            str(arguments["operation"]),
            *[str(arg) for arg in arguments.get("arguments", [])],
        ]
        super().validate(arguments)


class MavenTool(CommandTool):
    name = "java.maven"
    description = "Run safe Maven analysis, compile, test, or report goals."
    permissions = (Permission.COMMAND, Permission.WRITE, Permission.NETWORK)
    goals = {
        "validate",
        "compile",
        "test",
        "verify",
        "dependency:tree",
        "help:effective-pom",
    }
    allow_workspace_paths = True

    def validate(self, arguments: dict[str, Any]) -> None:
        self.policy.validate_tool_input(("cwd",), arguments)
        goal = str(arguments.get("goal", "test"))
        if goal not in self.goals:
            raise ValidationError(f"Unsupported Maven goal: {goal}")
        executable = Path("mvnw.cmd") if os.name == "nt" else Path("mvnw")
        cwd = self.policy.resolve_read(str(arguments["cwd"]))
        if (cwd / executable).is_file():
            command = [str(cwd / executable)]
        else:
            command = [self.policy.find_executable(("mvn", "mvn.cmd"))]
        arguments["command"] = [*command, goal, "-B", *arguments.get("arguments", [])]
        super().validate(arguments)


class GradleTool(CommandTool):
    name = "java.gradle"
    description = "Run safe Gradle analysis, compile, test, or dependency tasks."
    permissions = (Permission.COMMAND, Permission.WRITE, Permission.NETWORK)
    tasks = {"test", "compileJava", "dependencies", "build", "check"}
    allow_workspace_paths = True

    def validate(self, arguments: dict[str, Any]) -> None:
        self.policy.validate_tool_input(("cwd",), arguments)
        task = str(arguments.get("task", "test"))
        if task not in self.tasks:
            raise ValidationError(f"Unsupported Gradle task: {task}")
        cwd = self.policy.resolve_read(str(arguments["cwd"]))
        wrapper = cwd / ("gradlew.bat" if os.name == "nt" else "gradlew")
        command = str(wrapper) if wrapper.is_file() else self.policy.find_executable(
            ("gradle", "gradle.bat")
        )
        arguments["command"] = [command, task, "--console=plain", *arguments.get("arguments", [])]
        super().validate(arguments)


class JavaAnalysisTool(BaseTool):
    name = "java.analyze"
    description = "Inspect Java sources, build system, modules and common dependency problems."
    permissions = (Permission.READ,)
    input_schema = {
        "type": "object",
        "required": ["path"],
        "properties": {"path": {"type": "string"}},
    }
    output_schema = {"type": "object"}

    def execute(self, arguments: dict[str, Any]) -> Any:
        root = self.policy.resolve_read(str(arguments["path"]))
        java_files = sorted(root.rglob("*.java"))
        pom = root / "pom.xml"
        gradle = root / "build.gradle"
        gradle_kts = root / "build.gradle.kts"
        findings = []
        imports: set[str] = set()
        packages: set[str] = set()
        for path in java_files:
            content = path.read_text(encoding="utf-8", errors="replace")
            for line in content.splitlines():
                stripped = line.strip()
                if stripped.startswith("import "):
                    imports.add(stripped.removesuffix(";").removeprefix("import "))
                if stripped.startswith("package "):
                    packages.add(stripped.removesuffix(";").removeprefix("package "))
            if "TODO" in content or "FIXME" in content:
                findings.append({"file": str(path), "kind": "todo", "severity": "low"})
        build_system = (
            "maven"
            if pom.exists()
            else "gradle"
            if gradle.exists() or gradle_kts.exists()
            else "unknown"
        )
        return {
            "root": str(root),
            "build_system": build_system,
            "source_count": len(java_files),
            "packages": sorted(packages),
            "imports": sorted(imports),
            "findings": findings,
            "has_tests": any("src/test" in str(path) for path in java_files),
        }


class JavaFixTool(BaseTool):
    name = "java.apply_safe_fixes"
    description = "Apply conservative Java import fixes with backups."
    permissions = (Permission.READ, Permission.WRITE)
    input_schema = {
        "type": "object",
        "required": ["path", "build_output"],
        "properties": {"path": {"type": "string"}, "build_output": {"type": ["object", "string"]}},
    }
    output_schema = {"type": "object"}
    destructive = True
    common_imports = {
        "List": "java.util.List",
        "ArrayList": "java.util.ArrayList",
        "Map": "java.util.Map",
        "HashMap": "java.util.HashMap",
        "Set": "java.util.Set",
        "HashSet": "java.util.HashSet",
        "Optional": "java.util.Optional",
        "Collectors": "java.util.stream.Collectors",
        "LocalDate": "java.time.LocalDate",
        "LocalDateTime": "java.time.LocalDateTime",
    }

    def execute(self, arguments: dict[str, Any]) -> Any:
        root = self.policy.resolve_read(str(arguments["path"]))
        build = arguments["build_output"]
        if isinstance(build, dict):
            output = f"{build.get('stdout', '')}\n{build.get('stderr', '')}"
        else:
            output = str(build)
        missing = set(
            re.findall(r"(?:class|symbol: class)\s+([A-Z][A-Za-z0-9_]*)", output)
        )
        candidates = sorted(missing.intersection(self.common_imports))
        changes = []
        for path in sorted(root.rglob("*.java")):
            content = path.read_text(encoding="utf-8")
            additions = [
                self.common_imports[name]
                for name in candidates
                if re.search(rf"\b{re.escape(name)}\b", content)
                and f"import {self.common_imports[name]};" not in content
            ]
            if not additions:
                continue
            package = re.search(r"^package\s+[^;]+;\s*$", content, re.MULTILINE)
            import_block = "".join(f"import {name};\n" for name in additions)
            if package:
                position = package.end()
                updated = content[:position] + "\n\n" + import_block + content[position:]
            else:
                updated = import_block + "\n" + content
            backup = self._backup(path, root, content)
            path.write_text(updated, encoding="utf-8")
            changes.append({"path": str(path), "imports": additions, "backup": str(backup)})
        return {"changed": changes, "detected_missing_classes": sorted(missing)}

    def _backup(self, path: Path, root: Path, content: str) -> Path:
        relative = path.relative_to(root)
        backup_root = self.policy.resolve_path(".runtime/backups")
        backup = backup_root / relative
        backup.parent.mkdir(parents=True, exist_ok=True)
        if backup.exists():
            raise ValidationError(f"Backup already exists, refusing overwrite: {backup}")
        backup.write_text(content, encoding="utf-8")
        return backup
