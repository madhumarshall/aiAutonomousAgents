from __future__ import annotations

import json
import os
import queue
import subprocess
import threading
import time
import uuid
from pathlib import Path
from typing import Any

from foundry.core.safety import WorkspacePolicy
from foundry.core.types import Permission, ValidationError


class MCPClient:
    def __init__(
        self,
        command: list[str],
        *,
        cwd: Path,
        environment: dict[str, str] | None = None,
        timeout: int = 30,
    ) -> None:
        if not command or any(not isinstance(item, str) for item in command):
            raise ValidationError("MCP command must be a non-empty string array")
        self.command = command
        self.cwd = cwd
        self.environment = environment or {}
        self.timeout = timeout
        self.process: subprocess.Popen[str] | None = None
        self._lock = threading.Lock()

    def start(self) -> dict[str, Any]:
        if self.process:
            raise ValidationError("MCP server is already started")
        host = {
            key: os.environ[key]
            for key in (
                "PATH",
                "PATHEXT",
                "SYSTEMROOT",
                "WINDIR",
                "HOME",
                "USERPROFILE",
                "TMP",
                "TEMP",
            )
            if key in os.environ
        }
        env = {**host, **self.environment}
        self.process = subprocess.Popen(
            self.command,
            cwd=self.cwd,
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            shell=False,
        )
        initialized = self.request(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "autonomous-foundry", "version": "0.1.0"},
            },
        )
        self.notify("notifications/initialized", {})
        return initialized

    def request(self, method: str, params: dict[str, Any] | None = None) -> Any:
        if not self.process or not self.process.stdin or not self.process.stdout:
            raise ValidationError("MCP server is not running")
        request_id = str(uuid.uuid4())
        payload = {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params or {}}
        with self._lock:
            self.process.stdin.write(json.dumps(payload) + "\n")
            self.process.stdin.flush()
            deadline = time.monotonic() + self.timeout
            while True:
                line = self._read_line(deadline)
                if not line:
                    stderr = self.process.stderr.read() if self.process.stderr else ""
                    raise TimeoutError(
                        f"MCP server did not return request {request_id} "
                        f"within {self.timeout}s: {stderr[-2000:]}"
                    )
                response = json.loads(line)
                if response.get("id") != request_id:
                    continue
                if response.get("error"):
                    raise RuntimeError(f"MCP error {response['error']}")
                return response.get("result")

    def notify(self, method: str, params: dict[str, Any] | None = None) -> None:
        if not self.process or not self.process.stdin:
            raise ValidationError("MCP server is not running")
        payload = {"jsonrpc": "2.0", "method": method, "params": params or {}}
        with self._lock:
            self.process.stdin.write(json.dumps(payload) + "\n")
            self.process.stdin.flush()

    def tools(self) -> list[dict[str, Any]]:
        result = self.request("tools/list", {})
        return list(result.get("tools", []))

    def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        if not isinstance(name, str) or not name:
            raise ValidationError("MCP tool name is required")
        return self.request("tools/call", {"name": name, "arguments": arguments})

    def close(self) -> None:
        if not self.process:
            return
        self.process.terminate()
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait(timeout=5)
        self.process = None

    def _read_line(self, deadline: float) -> str:
        if not self.process or not self.process.stdout:
            return ""
        output: queue.Queue[str] = queue.Queue(maxsize=1)

        def read() -> None:
            output.put(self.process.stdout.readline() if self.process else "")

        threading.Thread(target=read, daemon=True).start()
        remaining = max(0.0, deadline - time.monotonic())
        if remaining == 0:
            return ""
        try:
            return output.get(timeout=remaining)
        except queue.Empty:
            self.process.terminate()
            return ""


class MCPManager:
    def __init__(self, workspace: Path, policy: WorkspacePolicy, config_path: Path) -> None:
        self.workspace = workspace.resolve()
        self.policy = policy
        self.config_path = config_path
        self.clients: dict[str, MCPClient] = {}
        self.configuration = self._load()
        self.registered_ids = self._registered_ids()

    def _load(self) -> dict[str, Any]:
        if not self.config_path.exists():
            return {}
        data = json.loads(self.config_path.read_text(encoding="utf-8"))
        servers = data.get("servers", {})
        if not isinstance(servers, dict):
            raise ValidationError("MCP config servers must be an object")
        return servers

    def list(self) -> list[dict[str, Any]]:
        return [
            {
                "id": name,
                "transport": config.get("transport", "stdio"),
                "active": bool(config.get("active", False)),
                "purpose": config.get("purpose", ""),
            }
            for name, config in self.configuration.items()
        ]

    def _registered_ids(self) -> set[str]:
        path = self.workspace / "registries" / "mcps.json"
        if not path.exists():
            return set()
        data = json.loads(path.read_text(encoding="utf-8"))
        return {str(item["id"]) for item in data.get("items", [])}

    def connect(self, server_id: str) -> MCPClient:
        self.policy.authorize((Permission.COMMAND,), f"connect MCP server {server_id}")
        if self.registered_ids and server_id not in self.registered_ids:
            raise ValidationError(f"MCP server is not registered by this workspace: {server_id}")
        try:
            config = self.configuration[server_id]
        except KeyError as exc:
            raise ValidationError(f"Unknown MCP server: {server_id}") from exc
        if not config.get("active", False):
            raise ValidationError(f"MCP server is registered but inactive: {server_id}")
        if config.get("transport", "stdio") != "stdio":
            raise ValidationError("Only stdio MCP transport is implemented")
        environment = {
            key: os.environ[value]
            for key, value in config.get("environment", {}).items()
            if value in os.environ
        }
        client = MCPClient(
            list(config.get("command", [])),
            cwd=self.policy.resolve_read(str(config.get("cwd", "."))),
            environment=environment,
            timeout=int(config.get("timeout", 30)),
        )
        client.start()
        self.clients[server_id] = client
        return client

    def close_all(self) -> None:
        for client in self.clients.values():
            client.close()
        self.clients.clear()
