"""Coordinator-owned mapping from an accepted policy task to one Report task."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Protocol
from uuid import uuid4

from urban_renewal_agent.multi_agent.report_contracts import ReportTaskRequest
from urban_renewal_agent.multi_agent.repository import SqliteJsonStore


class ReportAgentClient(Protocol):
    """The Coordinator's narrow client boundary for Report Agent submission."""

    def submit(self, request: ReportTaskRequest) -> dict[str, object]: ...


class CoordinatorReportService:
    """Persist report mappings without mutating the existing Policy parent record."""

    def __init__(
        self, policy_parent_store: SqliteJsonStore, mapping_path: Path, client: ReportAgentClient
    ) -> None:
        self._policy_parent_store = policy_parent_store
        self._mapping_path = mapping_path
        self._mapping_path.parent.mkdir(parents=True, exist_ok=True)
        self._client = client
        with self._connect() as connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS a4_coordinator_report_mappings "
                "(mapping_id TEXT PRIMARY KEY, idempotency_key TEXT UNIQUE NOT NULL, payload TEXT NOT NULL)"
            )

    def submit(
        self,
        policy_parent_task_id: str,
        *,
        audience: str,
        slide_count: int,
        template_preference: str | None = None,
        revision_of: str | None = None,
    ) -> dict[str, object]:
        parent = self._policy_parent_store.get_parent(policy_parent_task_id)
        if parent is None:
            raise LookupError(policy_parent_task_id)
        if revision_of is not None:
            previous = self.get(revision_of)
            if previous is None:
                raise LookupError(revision_of)
            if str(previous["policy_parent_task_id"]) != policy_parent_task_id:
                raise ValueError("report revision must retain its policy parent task")

        key = _idempotency_key(
            policy_parent_task_id, audience, slide_count, template_preference, revision_of
        )
        existing = self._get_by_key(key)
        if existing is not None:
            return existing
        request = ReportTaskRequest.from_dict(
            {
                "schema_version": "cityagent.report-task.v1",
                "policy_artifact": parent["artifact"],
                "audience": audience,
                "slide_count": slide_count,
                "session_id": parent["context_id"],
                "idempotency_key": key,
                "template_preference": template_preference,
            }
        )
        remote = self._client.submit(request)
        record = {
            "mapping_id": str(uuid4()),
            "policy_parent_task_id": policy_parent_task_id,
            "report_remote_task_id": remote["id"],
            "report_status": remote["status"],
            "report_artifact": remote["artifacts"][0]["parts"][0]["data"],
            "idempotency_key": key,
            "supersedes_mapping_id": revision_of,
        }
        self._save(record)
        return record

    def get(self, mapping_id: str) -> dict[str, object] | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT payload FROM a4_coordinator_report_mappings WHERE mapping_id = ?",
                (mapping_id,),
            ).fetchone()
        return None if row is None else json.loads(str(row[0]))

    def _get_by_key(self, key: str) -> dict[str, object] | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT payload FROM a4_coordinator_report_mappings WHERE idempotency_key = ?",
                (key,),
            ).fetchone()
        return None if row is None else json.loads(str(row[0]))

    def _save(self, record: dict[str, object]) -> None:
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO a4_coordinator_report_mappings (mapping_id, idempotency_key, payload) VALUES (?, ?, ?)",
                (
                    record["mapping_id"],
                    record["idempotency_key"],
                    json.dumps(record, ensure_ascii=False, sort_keys=True),
                ),
            )

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self._mapping_path)


def _idempotency_key(
    policy_id: str, audience: str, slides: int, template: str | None, revision_of: str | None = None
) -> str:
    values = json.dumps(
        [policy_id, audience, slides, template, revision_of],
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return "a4-" + hashlib.sha256(values.encode("utf-8")).hexdigest()
