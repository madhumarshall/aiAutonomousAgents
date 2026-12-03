from __future__ import annotations

import os
import re
import shutil
from pathlib import Path

from foundry.core.types import ApprovalRequired, Permission, ValidationError

SECRET_PATTERNS = (
    re.compile(r"(?i)(api[_-]?key|token|password|secret)\s*[:=]\s*[\"']?[A-Za-z0-9_./+=-]{8,}"),
    re.compile(r"\b(?:AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,})\b"),
)


class WorkspacePolicy:
    def __init__(
        self,
        workspace: Path,
        *,
        allow_write: bool = False,
        allow_command: bool = False,
        allow_network: bool = False,
        allow_external_write: bool = False,
        interactive: bool = False,
        approved_permissions: set[Permission] | None = None,
    ) -> None:
        self.workspace = workspace.resolve()
        self.allow_write = allow_write
        self.allow_command = allow_command
        self.allow_network = allow_network
        self.allow_external_write = allow_external_write
        self.interactive = interactive
        self.approved_permissions = approved_permissions or set()

    @property
    def authorized_permissions(self) -> set[Permission]:
        permissions = {Permission.READ}
        if self.allow_write:
            permissions.add(Permission.WRITE)
        if self.allow_command:
            permissions.add(Permission.COMMAND)
        if self.allow_network:
            permissions.add(Permission.NETWORK)
        if self.allow_external_write:
            permissions.add(Permission.EXTERNAL_WRITE)
        return permissions | self.approved_permissions

    def authorize(self, permissions: tuple[Permission, ...], action: str) -> None:
        for permission in permissions:
            if permission in self.authorized_permissions:
                continue
            if self.interactive and self._prompt(permission, action):
                self.approved_permissions.add(permission)
                continue
            raise ApprovalRequired(permission, action)

    def resolve_path(self, value: str | os.PathLike[str], *, allow_new: bool = True) -> Path:
        candidate = Path(value)
        if not candidate.is_absolute():
            candidate = self.workspace / candidate
        resolved = candidate.resolve()
        try:
            resolved.relative_to(self.workspace)
        except ValueError as exc:
            raise ValidationError(f"Path escapes workspace: {value}") from exc
        if not allow_new and not resolved.exists():
            raise ValidationError(f"Path does not exist: {value}")
        return resolved

    def resolve_read(self, value: str | os.PathLike[str]) -> Path:
        return self.resolve_path(value, allow_new=False)

    def validate_tool_input(
        self, required: tuple[str, ...], arguments: dict[str, object]
    ) -> None:
        missing = [name for name in required if name not in arguments]
        if missing:
            raise ValidationError("Missing required arguments: " + ", ".join(missing))

    def find_executable(self, names: tuple[str, ...]) -> str:
        for name in names:
            path = shutil.which(name)
            if path:
                return path
        raise ValidationError("Executable is unavailable: " + ", ".join(names))

    @staticmethod
    def _prompt(permission: Permission, action: str) -> bool:
        answer = input(f"Approve {permission.value} for '{action}'? [y/N]: ").strip().lower()
        return answer in {"y", "yes"}

    @staticmethod
    def redact(value: str) -> str:
        redacted = value
        for pattern in SECRET_PATTERNS:
            redacted = pattern.sub("[REDACTED]", redacted)
        return redacted

    def command_allowed(
        self, command: str, allowlist: set[str], *, workspace_paths: bool = False
    ) -> bool:
        path = Path(command)
        executable = path.name.lower()
        if executable not in allowlist and executable.removesuffix(".exe") not in allowlist:
            return False
        if path.parent == Path("."):
            return shutil.which(str(path)) is not None
        resolved = path.resolve()
        installed = shutil.which(path.name)
        if installed and resolved == Path(installed).resolve():
            return True
        if not workspace_paths:
            return False
        try:
            resolved.relative_to(self.workspace)
        except ValueError:
            return False
        return resolved.is_file()
