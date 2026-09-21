"""A single-process SQLite task store for the A1 development boundary."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from urban_renewal_agent.agent.domain.models import AgentTask, utc_now


class SqliteTaskRepository:
    """Persist opaque task snapshots; never share this file across agent-api replicas."""

    def __init__(self, database_path: Path) -> None:
        self._database_path = database_path
        self._database_path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_schema()

    def save(self, task: AgentTask) -> None:
        """Atomically insert or replace the latest JSON snapshot for one task."""

        with self._connect() as connection:
            connection.execute(
                "INSERT INTO agent_tasks (task_id, payload) VALUES (?, ?) "
                "ON CONFLICT(task_id) DO UPDATE SET payload = excluded.payload",
                (task.task_id, json.dumps(task.to_dict(), ensure_ascii=False, sort_keys=True)),
            )

    def get(self, task_id: str) -> AgentTask | None:
        """Load one task, returning no task rather than leaking storage details."""

        with self._connect() as connection:
            row = connection.execute(
                "SELECT payload FROM agent_tasks WHERE task_id = ?", (task_id,)
            ).fetchone()
        return None if row is None else AgentTask.from_dict(json.loads(str(row[0])))

    def mark_unfinished_interrupted(self) -> int:
        """Recover safely after a process restart without pretending work completed."""

        changed = 0
        with self._connect() as connection:
            rows = connection.execute("SELECT task_id, payload FROM agent_tasks").fetchall()
            for task_id, payload in rows:
                task = AgentTask.from_dict(json.loads(str(payload)))
                if task.status in {"queued", "running"}:
                    task.status = "interrupted"
                    task.stage = "completed"
                    task.failure = {
                        "category": "process_interrupted",
                        "retryable": True,
                        "message": "任务在服务重启前未完成。",
                    }
                    task.updated_at = utc_now()
                    connection.execute(
                        "UPDATE agent_tasks SET payload = ? WHERE task_id = ?",
                        (json.dumps(task.to_dict(), ensure_ascii=False, sort_keys=True), task_id),
                    )
                    changed += 1
        return changed

    def _ensure_schema(self) -> None:
        with self._connect() as connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS agent_tasks (task_id TEXT PRIMARY KEY, payload TEXT NOT NULL)"
            )

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self._database_path)
