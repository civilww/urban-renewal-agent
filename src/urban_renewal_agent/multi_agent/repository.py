"""Small SQLite stores for M1 task snapshots and idempotent parent mappings."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any


class SqliteJsonStore:
    """Persist immutable policy tasks and replaceable coordinator mapping snapshots."""

    def __init__(self, database_path: Path) -> None:
        self._database_path = database_path
        self._database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS m1_policy_tasks (task_id TEXT PRIMARY KEY, payload TEXT NOT NULL)"
            )
            connection.execute(
                "CREATE TABLE IF NOT EXISTS m1_parent_tasks "
                "(parent_task_id TEXT PRIMARY KEY, idempotency_key TEXT UNIQUE NOT NULL, payload TEXT NOT NULL)"
            )

            connection.execute(
                "CREATE TABLE IF NOT EXISTS a4_report_tasks "
                "(task_id TEXT PRIMARY KEY, idempotency_key TEXT UNIQUE NOT NULL, payload TEXT NOT NULL)"
            )

    def get_policy(self, task_id: str) -> dict[str, Any] | None:
        return self._get("m1_policy_tasks", "task_id", task_id)
    def get_report(self, task_id: str) -> dict[str, Any] | None:
        """Read one Report-Agent-owned task snapshot."""

        return self._get("a4_report_tasks", "task_id", task_id)

    def get_report_by_idempotency(self, idempotency_key: str) -> dict[str, Any] | None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT payload FROM a4_report_tasks WHERE idempotency_key = ?", (idempotency_key,)
            ).fetchone()
        return None if row is None else json.loads(str(row[0]))

    def save_report(self, record: dict[str, object]) -> None:
        payload = json.dumps(record, ensure_ascii=False, sort_keys=True)
        with self._connection() as connection:
            connection.execute(
                "INSERT INTO a4_report_tasks (task_id, idempotency_key, payload) VALUES (?, ?, ?) "
                "ON CONFLICT(task_id) DO UPDATE SET payload = excluded.payload",
                (str(record["task_id"]), str(record["idempotency_key"]), payload),
            )


    def save_policy_once(self, record: dict[str, object]) -> dict[str, Any]:
        """Keep a remote task artifact immutable once its task ID is recorded."""

        existing = self.get_policy(str(record["task_id"]))
        if existing is not None:
            return existing
        self._save("m1_policy_tasks", "task_id", str(record["task_id"]), record)
        return dict(record)

    def save_policy(self, record: dict[str, object]) -> None:
        """Replace a policy task snapshot while retaining its embedded artifact history."""

        self._save("m1_policy_tasks", "task_id", str(record["task_id"]), record)

    def get_parent(self, parent_task_id: str) -> dict[str, Any] | None:
        return self._get("m1_parent_tasks", "parent_task_id", parent_task_id)

    def get_parent_by_idempotency(self, idempotency_key: str) -> dict[str, Any] | None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT payload FROM m1_parent_tasks WHERE idempotency_key = ?", (idempotency_key,)
            ).fetchone()
        return None if row is None else json.loads(str(row[0]))

    def save_parent(self, record: dict[str, object]) -> None:
        payload = json.dumps(record, ensure_ascii=False, sort_keys=True)
        with self._connection() as connection:
            connection.execute(
                "INSERT INTO m1_parent_tasks (parent_task_id, idempotency_key, payload) VALUES (?, ?, ?) "
                "ON CONFLICT(parent_task_id) DO UPDATE SET payload = excluded.payload",
                (str(record["task_id"]), str(record["idempotency_key"]), payload),
            )

    def _get(self, table: str, key_column: str, key: str) -> dict[str, Any] | None:
        with self._connection() as connection:
            row = connection.execute(
                f"SELECT payload FROM {table} WHERE {key_column} = ?", (key,)
            ).fetchone()
        return None if row is None else json.loads(str(row[0]))

    def _save(self, table: str, key_column: str, key: str, record: dict[str, object]) -> None:
        payload = json.dumps(record, ensure_ascii=False, sort_keys=True)
        with self._connection() as connection:
            connection.execute(
                f"INSERT INTO {table} ({key_column}, payload) VALUES (?, ?) "
                f"ON CONFLICT({key_column}) DO UPDATE SET payload = excluded.payload",
                (key, payload),
            )

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self._database_path)

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = self._connect()
        try:
            with connection:
                yield connection
        finally:
            connection.close()
