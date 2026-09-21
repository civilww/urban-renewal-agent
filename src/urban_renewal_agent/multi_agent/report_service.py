"""Persist deterministic A4 report drafts without model or file capabilities."""

from __future__ import annotations

from uuid import uuid4

from urban_renewal_agent.multi_agent.report_contracts import (
    REPORT_TASK_SCHEMA_VERSION,
    ReportTaskRequest,
    render_report_draft,
)
from urban_renewal_agent.multi_agent.repository import SqliteJsonStore


class ReportAgentService:
    """Own Report-Agent task state and immutable content-draft history."""

    def __init__(self, repository: SqliteJsonStore) -> None:
        self._repository = repository

    def submit(self, request: ReportTaskRequest) -> dict[str, object]:
        existing = self._repository.get_report_by_idempotency(request.idempotency_key)
        if existing is not None:
            return existing
        business_status, artifact = render_report_draft(request)
        record: dict[str, object] = {
            "task_id": str(uuid4()),
            "context_id": request.session_id,
            "artifact_id": str(uuid4()),
            "a2a_status": "completed" if business_status == "draft_ready" else "failed",
            "business_status": business_status,
            "artifact": artifact,
            "artifact_history": [],
            "idempotency_key": request.idempotency_key,
            "request": request.to_dict(),
        }
        self._repository.save_report(record)
        return record

    def get(self, task_id: str) -> dict[str, object] | None:
        return self._repository.get_report(task_id)


def report_a2a_task(record: dict[str, object]) -> dict[str, object]:
    """Render an A2A task without granting access to an output file."""

    state = "TASK_STATE_COMPLETED" if record["a2a_status"] == "completed" else "TASK_STATE_FAILED"
    return {
        "id": record["task_id"],
        "contextId": record["context_id"],
        "status": {"state": state},
        "artifacts": [{"artifactId": record["artifact_id"], "name": REPORT_TASK_SCHEMA_VERSION, "parts": [{"data": record["artifact"]}]}],
        "metadata": {"businessStatus": record["business_status"], "generationPath": "deterministic_content_draft"},
    }
