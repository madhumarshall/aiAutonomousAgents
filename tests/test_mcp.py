from __future__ import annotations

import json
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from foundry.core.safety import WorkspacePolicy  # noqa: E402
from foundry.mcp import MCPClient, MCPManager  # noqa: E402


class MCPManagerTests(unittest.TestCase):
    def test_registered_servers_are_inactive_and_not_started_implicitly(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / "mcp.json"
            config.write_text(
                json.dumps(
                    {
                        "servers": {
                            "filesystem": {
                                "active": False,
                                "transport": "stdio",
                                "command": ["DO_NOT_EXECUTE"],
                                "purpose": "test",
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )
            manager = MCPManager(root, WorkspacePolicy(root, allow_command=True), config)
            self.assertEqual(
                [
                    {
                        "id": "filesystem",
                        "transport": "stdio",
                        "active": False,
                        "purpose": "test",
                    }
                ],
                manager.list(),
            )
            with self.assertRaisesRegex(Exception, "inactive"):
                manager.connect("filesystem")
            self.assertEqual({}, manager.clients)

    def test_json_rpc_ignores_notifications_and_matches_request_id(self) -> None:
        class Process:
            def __init__(self) -> None:
                self.stdin = io.StringIO()
                self.stdout = io.StringIO()
                self.stderr = io.StringIO()

            def terminate(self) -> None:
                return None

            def wait(self, timeout: int) -> int:
                return 0

        client = MCPClient(["server"], cwd=Path.cwd(), timeout=1)
        client.process = Process()

        original_stdout = client.process.stdout
        original_stdout.write(
            '{"jsonrpc":"2.0","method":"notifications/message"}\n'
            '{"jsonrpc":"2.0","id":"different","result":{}}\n'
        )
        original_stdout.seek(0)
        sent_id = ""

        def submit_then_read() -> str:
            nonlocal sent_id
            sent = json.loads(client.process.stdin.getvalue().strip())
            sent_id = sent["id"]
            return json.dumps({"jsonrpc": "2.0", "id": sent_id, "result": {"ok": True}})

        class MatchingStdout:
            def __init__(self) -> None:
                self.lines = [
                    json.dumps({"jsonrpc": "2.0", "method": "notifications/message"}),
                ]

            def readline(self) -> str:
                if self.lines:
                    return self.lines.pop(0) + "\n"
                return submit_then_read() + "\n"

        client.process.stdout = MatchingStdout()
        self.assertEqual({"ok": True}, client.request("tools/list", {}))

    def test_mcp_does_not_inherit_unrelated_environment_secrets(self) -> None:
        class Process:
            def __init__(self, command, **kwargs) -> None:
                self.command = command
                self.kwargs = kwargs
                self.stdin = io.StringIO()
                self.stdout = io.StringIO()
                self.stderr = io.StringIO()

            def terminate(self) -> None:
                return None

            def wait(self, timeout: int) -> int:
                return 0

        with patch.dict(os.environ, {"OPENAI_API_KEY": "secret", "PATH": "safe"}):
            client = MCPClient(["server"], cwd=Path.cwd())
            def start_process(command, **kwargs):
                return Process(command, **kwargs)

            with patch(
                "foundry.mcp.client.subprocess.Popen",
                side_effect=start_process,
            ):
                with patch.object(client, "request", return_value={}), patch.object(
                    client, "notify"
                ):
                    client.start()
        child_env = client.process.kwargs.get("env", {}) if client.process else {}
        self.assertNotIn("OPENAI_API_KEY", child_env)


if __name__ == "__main__":
    unittest.main()
