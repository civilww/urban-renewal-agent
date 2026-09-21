"""REST coverage for Coordinator's isolated Report dispatch endpoint."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from urban_renewal_agent.multi_agent.api import create_coordinator_app
from urban_renewal_agent.multi_agent.report_coordination import CoordinatorReportService
from urban_renewal_agent.multi_agent.report_service import ReportAgentService, report_a2a_task
from urban_renewal_agent.multi_agent.repository import SqliteJsonStore
from urban_renewal_agent.multi_agent.services import CoordinatorService


class CoordinatorReportApiTests(unittest.TestCase):
    def test_dispatches_saved_grounded_parent_to_report_mapping(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            store = SqliteJsonStore(Path(directory) / "coordinator.sqlite3")
            store.save_parent(_parent())
            report = ReportAgentService(SqliteJsonStore(Path(directory) / "report.sqlite3"))
            dispatch = CoordinatorReportService(
                store, Path(directory) / "mapping.sqlite3", _ReportLoopback(report)
            )
            app = create_coordinator_app(
                service_factory=lambda: CoordinatorService(store, _PolicyUnused()),
                report_service_factory=lambda: dispatch,
                shared_token="token",
            )
            with TestClient(app) as client:
                response = client.post(
                    "/tasks/policy-parent/report",
                    headers={"Authorization": "Bearer token", "A2A-Version": "1.0"},
                    json={"audience": "非技术听众", "slide_count": 6},
                )
                revision = client.post(
                    f"/reports/{response.json()['mapping_id']}/revisions",
                    headers={"Authorization": "Bearer token", "A2A-Version": "1.0"},
                    json={"audience": "项目审查组", "slide_count": 7},
                )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(revision.status_code, 200)
        self.assertEqual(revision.json()["supersedes_mapping_id"], response.json()["mapping_id"])
        self.assertEqual(response.json()["report_artifact"]["business_status"], "draft_ready")


class _PolicyUnused:
    def submit(self, request: object, remote_task_id: str) -> dict[str, object]:
        raise AssertionError

    def cancel(self, remote_task_id: str) -> dict[str, object]:
        raise AssertionError

    def get(self, remote_task_id: str) -> dict[str, object] | None:
        raise AssertionError


class _ReportLoopback:
    def __init__(self, service: ReportAgentService) -> None:
        self._service = service

    def submit(self, request: object) -> dict[str, object]:
        return report_a2a_task(self._service.submit(request))


def _parent() -> dict[str, object]:
    return {
        "task_id": "policy-parent",
        "context_id": "a4",
        "artifact_id": "policy-artifact",
        "a2a_status": "completed",
        "business_status": "grounded",
        "artifact": {
            "schema_version": "cityagent.policy-task.v1",
            "generation_path": "rag_answer",
            "business_status": "grounded",
            "answer": "已验收政策。〔chunk-001〕",
            "source_snapshot": [{"chunk_id": "chunk-001"}],
        },
        "remote_task_id": "remote",
        "remote_context_id": "a4",
        "idempotency_key": "policy-parent",
        "request": {
            "schema_version": "cityagent.policy-task.v1",
            "query": "测试",
            "city": "上海市",
            "session_id": "a4",
            "idempotency_key": "policy-parent",
        },
        "artifact_history": [],
    }
