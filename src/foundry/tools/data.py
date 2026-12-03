from __future__ import annotations

import csv
import json
import urllib.error
import urllib.request
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from foundry.core.types import Permission, ValidationError
from foundry.tools.base import BaseTool


class DataProcessTool(BaseTool):
    name = "data.process"
    description = "Summarize JSON or CSV data in the workspace."
    permissions = (Permission.READ,)
    input_schema = {
        "type": "object",
        "required": ["path", "operation"],
        "properties": {
            "path": {"type": "string"},
            "operation": {"enum": ["summary"]},
        },
    }
    output_schema = {"type": "object"}

    def execute(self, arguments: dict[str, Any]) -> Any:
        path = self.policy.resolve_read(str(arguments["path"]))
        if path.suffix.lower() == ".json":
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return {
                    "format": "json",
                    "record_count": len(data),
                    "sample_keys": self._keys(data[:25]),
                }
            if isinstance(data, Mapping):
                return {"format": "json", "record_count": 1, "keys": sorted(map(str, data))}
            return {"format": "json", "value_type": type(data).__name__}
        if path.suffix.lower() == ".csv":
            with path.open(encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle)
                rows = list(reader)
                return {
                    "format": "csv",
                    "columns": reader.fieldnames or [],
                    "record_count": len(rows),
                    "missing_cells": sum(
                        1 for row in rows for value in row.values() if value in {"", None}
                    ),
                }
        raise ValidationError("Only JSON and CSV processing are supported")

    @staticmethod
    def _keys(rows: list[Any]) -> list[str]:
        keys = {
            str(key)
            for row in rows
            if isinstance(row, Mapping)
            for key in row.keys()
        }
        return sorted(keys)


class HttpRequestTool(BaseTool):
    name = "api.request"
    description = "Perform an authorized bounded HTTP GET or HEAD request."
    permissions = (Permission.NETWORK,)
    input_schema = {
        "type": "object",
        "required": ["url"],
        "properties": {
            "url": {"type": "string"},
            "method": {"enum": ["GET", "HEAD"]},
            "headers": {"type": "object"},
            "timeout": {"type": "integer"},
            "max_bytes": {"type": "integer"},
        },
    }
    output_schema = {"type": "object"}

    def validate(self, arguments: dict[str, Any]) -> None:
        super().validate(arguments)
        url = str(arguments["url"])
        if not url.startswith(("https://", "http://")):
            raise ValidationError("url must use http or https")
        if str(arguments.get("method", "GET")).upper() not in {"GET", "HEAD"}:
            raise ValidationError("Only GET and HEAD are permitted without external-write approval")

    def execute(self, arguments: dict[str, Any]) -> Any:
        request = urllib.request.Request(
            str(arguments["url"]),
            method=str(arguments.get("method", "GET")).upper(),
            headers={str(k): str(v) for k, v in arguments.get("headers", {}).items()},
        )
        timeout = min(max(int(arguments.get("timeout", 30)), 1), 120)
        limit = min(int(arguments.get("max_bytes", 1_000_000)), 5_000_000)
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                body = response.read(limit + 1)
                return {
                    "status": response.status,
                    "headers": dict(response.headers.items()),
                    "body": body[:limit].decode("utf-8", errors="replace"),
                    "truncated": len(body) > limit,
                }
        except urllib.error.HTTPError as exc:
            return {
                "status": exc.code,
                "headers": dict(exc.headers.items()),
                "body": exc.read(limit).decode("utf-8", errors="replace"),
                "truncated": False,
            }
