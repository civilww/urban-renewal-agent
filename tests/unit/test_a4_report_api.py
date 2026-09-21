"""A2A REST tests for the Report Agent's isolated safe boundary."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from urban_renewal_agent.multi_agent.report_api import create_report_app
from urban_renewal_agent.multi_agent.report_service import ReportAgentService
from urban_renewal_agent.multi_agent.repository import SqliteJsonStore


class ReportApiTests(unittest.TestCase):
    def test_authenticated_request_persists_a_draft_and_is_readable(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            app = create_report_app(
                shared_token="report-token",
                service_factory=lambda: ReportAgentService(SqliteJsonStore(Path(directory) / "tasks.sqlite3")),
            )
            headers = {"Authorization": "Bearer report-token", "A2A-Version": "1.0"}
            with TestClient(app) as client:
                created = client.post("/message:send", headers=headers, json=_message()).json()
                read = client.get(f"/tasks/{created['id']}", headers=headers).json()

        self.assertEqual(created["status"]["state"], "TASK_STATE_COMPLETED")
        self.assertEqual(read["id"], created["id"])
        self.assertEqual(read["metadata"]["generationPath"], "deterministic_content_draft")

    def test_missing_token_is_rejected(self) -> None:
        app = create_report_app(shared_token="report-token", service_factory=lambda: _service())
        with TestClient(app) as client:
            response = client.post("/message:send", json=_message())
        self.assertEqual(response.status_code, 401)


def _service() -> ReportAgentService:
    return ReportAgentService(SqliteJsonStore(Path(tempfile.gettempdir()) / "a4-report-api-test.sqlite3"))


def _message() -> dict[str, object]:
    return {"message": {"role": "ROLE_USER", "parts": [{"data": {"schema_version": "cityagent.report-task.v1", "policy_artifact": {"schema_version": "cityagent.policy-task.v1", "generation_path": "rag_answer", "business_status": "grounded", "answer": "依据正文。〔chunk-001〕", "source_snapshot": [{"chunk_id": "chunk-001"}]}, "audience": "非技术听众", "slide_count": 6, "session_id": "report-api", "idempotency_key": "report-api-001"}}]}}
