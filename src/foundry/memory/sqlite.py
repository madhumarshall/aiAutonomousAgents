from __future__ import annotations

import json
import re
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Mapping


_SENSITIVE_KEYS = {
    "api_key",
    "apikey",
    "authorization",
    "access_token",
    "refresh_token",
    "token",
    "credential",
    "credentials",
    "password",
    "passwd",
    "secret",
    "client_secret",
    "private_key",
}
_SECRET_PATTERN = re.compile(
    r"(?i)(bearer\s+[A-Za-z0-9._~+/=-]{12,}|"
    r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|"
    r"\b(?:sk-[A-Za-z0-9_-]{16,}|gsk_[A-Za-z0-9]{16,}|"
    r"hf_[A-Za-z0-9]{16,}|AIza[0-9A-Za-z_-]{20,})\b)"
)


class SQLiteStateStore:
    """Project-scoped persistent runtime state using SQLite only."""

    def __init__(self, path: str | Path, project_id: str) -> None:
        if not str(project_id).strip():
            raise ValueError("project_id is required")
        self.path = Path(path)
        self.project_id = str(project_id)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(self.path)
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._initialize()

    def __enter__(self) -> SQLiteStateStore:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def close(self) -> None:
        self._connection.close()

    def _initialize(self) -> None:
        self._connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS conversation_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                metadata TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS ix_conversation_project
                ON conversation_messages(project_id, id);

            CREATE TABLE IF NOT EXISTS task_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id TEXT NOT NULL,
                task_id TEXT NOT NULL,
                entry_type TEXT NOT NULL,
                content TEXT NOT NULL,
                status TEXT NOT NULL,
                metadata TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS ix_tasks_project
                ON task_entries(project_id, task_id, id);

            CREATE TABLE IF NOT EXISTS project_knowledge (
                project_id TEXT NOT NULL,
                key TEXT NOT NULL,
                value TEXT NOT NULL,
                metadata TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                PRIMARY KEY(project_id, key)
            );

            CREATE TABLE IF NOT EXISTS execution_steps (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id TEXT NOT NULL,
                task_id TEXT NOT NULL,
                step_number INTEGER NOT NULL,
                name TEXT NOT NULL,
                status TEXT NOT NULL,
                details TEXT NOT NULL DEFAULT '',
                metadata TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(project_id, task_id, step_number)
            );
            CREATE INDEX IF NOT EXISTS ix_steps_project
                ON execution_steps(project_id, task_id, step_number);

            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id TEXT NOT NULL,
                action TEXT NOT NULL,
                target_type TEXT NOT NULL,
                target_id TEXT,
                status TEXT NOT NULL,
                metadata TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS ix_history_project
                ON history(project_id, id);
            """
        )
        self._connection.commit()

    def append_message(
        self, role: str, content: str, metadata: Mapping[str, Any] | None = None
    ) -> int:
        _assert_safe_text(content)
        role = role.strip()
        if not role:
            raise ValueError("role is required")
        cursor = self._connection.execute(
            "INSERT INTO conversation_messages "
            "(project_id, role, content, metadata, created_at) VALUES (?, ?, ?, ?, ?)",
            (self.project_id, role, content, _encode_metadata(metadata), _now()),
        )
        self._connection.commit()
        return int(cursor.lastrowid)

    def conversation(
        self, limit: int | None = None, max_chars: int | None = None
    ) -> list[dict[str, Any]]:
        rows = self._connection.execute(
            "SELECT * FROM conversation_messages "
            "WHERE project_id = ? ORDER BY id DESC",
            (self.project_id,),
        ).fetchall()
        selected: list[sqlite3.Row] = []
        used = 0
        for row in rows:
            if limit is not None and len(selected) >= limit:
                break
            length = len(row["content"])
            if max_chars is not None and selected and used + length > max_chars:
                break
            if max_chars is not None and not selected and length > max_chars:
                selected.append(
                    dict(row) | {"content": row["content"][-max_chars:]}
                )
                break
            selected.append(row)
            used += length
        return [_decode_row(row) for row in reversed(selected)]

    def add_task_entry(
        self,
        task_id: str,
        entry_type: str,
        content: str,
        status: str = "pending",
        metadata: Mapping[str, Any] | None = None,
    ) -> int:
        _require(task_id, "task_id")
        _require(entry_type, "entry_type")
        _assert_safe_text(content)
        now = _now()
        cursor = self._connection.execute(
            "INSERT INTO task_entries "
            "(project_id, task_id, entry_type, content, status, metadata, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                self.project_id,
                task_id,
                entry_type,
                content,
                status,
                _encode_metadata(metadata),
                now,
                now,
            ),
        )
        self._connection.commit()
        return int(cursor.lastrowid)

    def task_entries(
        self, task_id: str | None = None, status: str | None = None
    ) -> list[dict[str, Any]]:
        query = "SELECT * FROM task_entries WHERE project_id = ?"
        values: list[Any] = [self.project_id]
        if task_id is not None:
            query += " AND task_id = ?"
            values.append(task_id)
        if status is not None:
            query += " AND status = ?"
            values.append(status)
        query += " ORDER BY id"
        return [
            _decode_row(row)
            for row in self._connection.execute(query, values).fetchall()
        ]

    def update_task_entry_status(
        self, entry_id: int, status: str, metadata: Mapping[str, Any] | None = None
    ) -> bool:
        values: list[Any] = [status, _now()]
        metadata_sql = ""
        if metadata is not None:
            metadata_sql = ", metadata = ?"
            values.append(_encode_metadata(metadata))
        values.extend([self.project_id, entry_id])
        cursor = self._connection.execute(
            f"UPDATE task_entries SET status = ?, updated_at = ?{metadata_sql} "
            "WHERE project_id = ? AND id = ?",
            values,
        )
        self._connection.commit()
        return cursor.rowcount == 1

    def put_knowledge(
        self, key: str, value: str, metadata: Mapping[str, Any] | None = None
    ) -> None:
        _require(key, "key")
        _assert_safe_text(value)
        now = _now()
        self._connection.execute(
            "INSERT INTO project_knowledge "
            "(project_id, key, value, metadata, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(project_id, key) DO UPDATE SET "
            "value = excluded.value, metadata = excluded.metadata, "
            "updated_at = excluded.updated_at",
            (
                self.project_id,
                key,
                value,
                _encode_metadata(metadata),
                now,
                now,
            ),
        )
        self._connection.commit()

    def get_knowledge(self, key: str) -> dict[str, Any] | None:
        row = self._connection.execute(
            "SELECT * FROM project_knowledge WHERE project_id = ? AND key = ?",
            (self.project_id, key),
        ).fetchone()
        return _decode_row(row) if row else None

    def knowledge(self) -> list[dict[str, Any]]:
        rows = self._connection.execute(
            "SELECT * FROM project_knowledge WHERE project_id = ? ORDER BY key",
            (self.project_id,),
        ).fetchall()
        return [_decode_row(row) for row in rows]

    def record_step(
        self,
        task_id: str,
        step_number: int,
        name: str,
        status: str,
        details: str = "",
        metadata: Mapping[str, Any] | None = None,
    ) -> int:
        _require(task_id, "task_id")
        _require(name, "name")
        _assert_safe_text(details)
        now = _now()
        cursor = self._connection.execute(
            "INSERT INTO execution_steps "
            "(project_id, task_id, step_number, name, status, details, metadata, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(project_id, task_id, step_number) DO UPDATE SET "
            "name = excluded.name, status = excluded.status, details = excluded.details, "
            "metadata = excluded.metadata, updated_at = excluded.updated_at",
            (
                self.project_id,
                task_id,
                step_number,
                name,
                status,
                details,
                _encode_metadata(metadata),
                now,
                now,
            ),
        )
        self._connection.commit()
        return int(cursor.lastrowid)

    def start_execution(
        self, project_id: str, goal: str, plan: Mapping[str, Any]
    ) -> int:
        if project_id != self.project_id:
            raise ValueError("execution project does not match the state store")
        return self.add_task_entry(
            project_id, "execution", goal, "running", {"plan": plan}
        )

    def record_execution_step(
        self,
        project_id: str,
        step_id: str,
        agent: str,
        capability: str,
        status: str,
        details: Mapping[str, Any],
    ) -> int:
        if project_id != self.project_id:
            raise ValueError("execution project does not match the state store")
        existing = self.steps(project_id)
        matching = [row for row in existing if row["metadata"].get("step_id") == step_id]
        step_number = (
            int(matching[0]["step_number"]) if matching else len(existing) + 1
        )
        return self.record_step(
            project_id,
            step_number,
            f"{agent}:{capability}",
            status,
            json.dumps(_redact(details), ensure_ascii=False),
            {"step_id": step_id},
        )

    def finish_execution(
        self, project_id: str, status: str, summary: Mapping[str, Any]
    ) -> int:
        if project_id != self.project_id:
            raise ValueError("execution project does not match the state store")
        self.put_knowledge(
            f"execution:{project_id}:summary",
            json.dumps(_redact(summary), ensure_ascii=False),
            {"status": status},
        )
        return self.record_history(
            "finish_execution",
            "execution",
            project_id,
            status,
            {"summary": summary},
        )

    def steps(self, task_id: str) -> list[dict[str, Any]]:
        rows = self._connection.execute(
            "SELECT * FROM execution_steps "
            "WHERE project_id = ? AND task_id = ? ORDER BY step_number",
            (self.project_id, task_id),
        ).fetchall()
        return [_decode_row(row) for row in rows]

    def record_history(
        self,
        action: str,
        target_type: str,
        target_id: str | None = None,
        status: str = "recorded",
        metadata: Mapping[str, Any] | None = None,
    ) -> int:
        _require(action, "action")
        _require(target_type, "target_type")
        cursor = self._connection.execute(
            "INSERT INTO history "
            "(project_id, action, target_type, target_id, status, metadata, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                self.project_id,
                action,
                target_type,
                target_id,
                status,
                _encode_metadata(metadata),
                _now(),
            ),
        )
        self._connection.commit()
        return int(cursor.lastrowid)

    def history(
        self, limit: int = 100, action: str | None = None
    ) -> list[dict[str, Any]]:
        if limit <= 0:
            return []
        query = "SELECT * FROM history WHERE project_id = ?"
        values: list[Any] = [self.project_id]
        if action is not None:
            query += " AND action = ?"
            values.append(action)
        query += " ORDER BY id DESC LIMIT ?"
        values.append(limit)
        rows = self._connection.execute(query, values).fetchall()
        return [_decode_row(row) for row in reversed(rows)]

    def clear_project(self) -> None:
        """Remove only this store's project while preserving other projects."""
        for table in (
            "conversation_messages",
            "task_entries",
            "project_knowledge",
            "execution_steps",
            "history",
        ):
            self._connection.execute(
                f"DELETE FROM {table} WHERE project_id = ?", (self.project_id,)
            )
        self._connection.commit()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _require(value: str, name: str) -> None:
    if not value.strip():
        raise ValueError(f"{name} is required")


def _assert_safe_text(value: str) -> None:
    if _SECRET_PATTERN.search(value):
        raise ValueError("refusing to persist a credential or private key")


def _redact(value: Any, key: str | None = None) -> Any:
    if key is not None and key.lower() in _SENSITIVE_KEYS:
        return "[REDACTED]"
    if isinstance(value, Mapping):
        return {str(k): _redact(v, str(k)) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_redact(item) for item in value]
    if isinstance(value, str):
        return _SECRET_PATTERN.sub("[REDACTED]", value)
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return repr(value)


def _encode_metadata(metadata: Mapping[str, Any] | None) -> str:
    return json.dumps(_redact(metadata or {}), ensure_ascii=False, sort_keys=True)


def _decode_row(row: sqlite3.Row | Mapping[str, Any]) -> dict[str, Any]:
    result = dict(row)
    result["metadata"] = json.loads(result.get("metadata") or "{}")
    return result
