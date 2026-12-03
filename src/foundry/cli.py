from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

from foundry.core.safety import WorkspacePolicy
from foundry.core.types import Permission
from foundry.mcp import MCPManager
from foundry.models import ModelRequest, create_provider
from foundry.runtime import FoundryRuntime


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="foundry",
        description="Enterprise Autonomous System Foundry",
    )
    parser.add_argument(
        "--workspace",
        default=os.environ.get("FOUNDRY_WORKSPACE", "."),
        help="Authorized workspace root.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    plan = subparsers.add_parser("plan", help="Create an execution plan without running it.")
    plan.add_argument("task")
    _add_task_arguments(plan)

    run = subparsers.add_parser("run", help="Plan and autonomously execute a task.")
    run.add_argument("task")
    _add_task_arguments(run)
    _add_permissions(run)
    run.add_argument("--provider")
    run.add_argument("--model")

    tools = subparsers.add_parser("tools", help="List executable tool contracts.")
    tools.add_argument("--json", action="store_true")

    subparsers.add_parser("skills", help="List executable skills.")
    subparsers.add_parser("providers", help="List supported provider adapters.")

    ask = subparsers.add_parser("ask", help="Call a configured provider directly.")
    ask.add_argument("question")
    ask.add_argument("--provider", required=True)
    ask.add_argument("--model")
    ask.add_argument("--approve-network", action="store_true")
    ask.add_argument("--interactive", action="store_true")

    history = subparsers.add_parser("history", help="Read persistent execution history.")
    history.add_argument("project_id")
    history.add_argument("--limit", type=int, default=100)

    mcp = subparsers.add_parser("mcp", help="Inspect or call configured MCP servers.")
    mcp_sub = mcp.add_subparsers(dest="mcp_command", required=True)
    mcp_sub.add_parser("list")
    connect = mcp_sub.add_parser("connect")
    connect.add_argument("server")
    call = mcp_sub.add_parser("call")
    call.add_argument("server")
    call.add_argument("tool")
    call.add_argument("arguments")
    connect.add_argument("--approve-command", action="store_true")
    call.add_argument("--approve-command", action="store_true")
    call.add_argument("--approve-network", action="store_true")
    call.add_argument("--approve-external-write", action="store_true")
    return parser


def _add_task_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--target", default=".")
    parser.add_argument("--project-id")
    parser.add_argument("--url")
    parser.add_argument("--apply-fixes", action="store_true")


def _add_permissions(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--approve-write", action="store_true")
    parser.add_argument("--approve-command", action="store_true")
    parser.add_argument("--approve-network", action="store_true")
    parser.add_argument("--approve-external-write", action="store_true")
    parser.add_argument("--interactive", action="store_true")


def _policy(args: argparse.Namespace, root: Path) -> WorkspacePolicy:
    return WorkspacePolicy(
        root,
        allow_write=getattr(args, "approve_write", False),
        allow_command=getattr(args, "approve_command", False),
        allow_network=getattr(args, "approve_network", False),
        allow_external_write=getattr(args, "approve_external_write", False),
        interactive=getattr(args, "interactive", False),
    )


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = Path(args.workspace).resolve()
    if not root.is_dir():
        parser.error(f"Workspace does not exist: {root}")
    try:
        if args.command == "plan":
            runtime = FoundryRuntime(root, _policy(args, root))
            result = runtime.plan(
                args.task,
                args.target,
                url=args.url,
                apply_fixes=args.apply_fixes,
                project_id=args.project_id,
            )
            _print_json(result.to_dict())
        elif args.command == "run":
            runtime = FoundryRuntime(root, _policy(args, root))
            result = runtime.run(
                args.task,
                args.target,
                url=args.url,
                apply_fixes=args.apply_fixes,
                project_id=args.project_id,
                provider=args.provider,
                model=args.model,
            )
            _print_json(result)
        elif args.command == "tools":
            contracts = FoundryRuntime(root, _policy(args, root)).tools.list()
            if args.json:
                _print_json(contracts)
            else:
                for contract in contracts:
                    permissions = ", ".join(contract["permissions"]) or "none"
                    print(f"{contract['id']}: {contract['description']} [{permissions}]")
        elif args.command == "skills":
            _print_json(FoundryRuntime(root, _policy(args, root)).skills.list())
        elif args.command == "providers":
            _print_json(
                {
                    "supported": [
                        "openai",
                        "anthropic",
                        "gemini",
                        "groq",
                        "huggingface",
                        "ollama",
                    ],
                    "configuration": "Set FOUNDRY_PROVIDER and provider API-key/model environment variables.",
                    "custom": "Compatible providers can be registered in code without orchestrator changes.",
                }
            )
        elif args.command == "ask":
            config_path = root / "config" / "providers.json"
            provider = create_provider(
                args.provider,
                **({"model": args.model} if args.model else {}),
                **({"config_path": config_path} if config_path.exists() else {}),
            )
            _policy(args, root).authorize(
                (Permission.NETWORK,),
                f"use model provider {provider.name}",
            )
            response = provider.complete(
                ModelRequest(
                    messages=[{"role": "user", "content": args.question}],
                    model=args.model,
                    max_output_tokens=2048,
                )
            )
            _print_json(
                {
                    "provider": response.provider,
                    "model": response.model,
                    "text": response.text,
                    "usage": response.usage.__dict__,
                }
            )
        elif args.command == "history":
            _print_json(
                FoundryRuntime(root, _policy(args, root)).history(
                    args.project_id, args.limit
                )
            )
        elif args.command == "mcp":
            _handle_mcp(args, root, parser)
        return 0
    except Exception as exc:
        print(
            json.dumps(
                {
                    "status": "error",
                    "error_type": type(exc).__name__,
                    "message": str(exc),
                },
                indent=2,
            ),
            file=sys.stderr,
        )
        return 1


def _handle_mcp(
    args: argparse.Namespace,
    root: Path,
    parser: argparse.ArgumentParser,
) -> None:
    manager = MCPManager(
        root,
        _policy(args, root),
        root / "config" / "mcp.json",
    )
    if args.mcp_command == "list":
        _print_json(manager.list())
        return
    client = manager.connect(args.server)
    try:
        if args.mcp_command == "connect":
            _print_json(client.tools())
        elif args.mcp_command == "call":
            manager.policy.authorize(
                (Permission.NETWORK, Permission.EXTERNAL_WRITE),
                f"call MCP tool {args.tool}",
            )
            _print_json(
                client.call_tool(args.tool, json.loads(args.arguments))
            )
    finally:
        manager.close_all()


def _print_json(value: Any) -> None:
    print(json.dumps(value, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    raise SystemExit(main())
