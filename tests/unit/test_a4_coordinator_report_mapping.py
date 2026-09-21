"""Coordinator-to-Report mapping tests keep Policy parent history untouched."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from urban_renewal_agent.multi_agent.report_coordination import CoordinatorReportService
from urban_renewal_agent.multi_agent.report_service import ReportAgentService, report_a2a_task
from urban_renewal_agent.multi_agent.repository import SqliteJsonStore


class CoordinatorReportMappingTests(unittest.TestCase):
    def test_accepted_parent_creates_and_reuses_a_separate_report_mapping(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            policy_store = SqliteJsonStore(Path(directory) / "coordinator.sqlite3")
            policy_store.save_parent(_parent("policy-parent", "grounded"))
            report = ReportAgentService(SqliteJsonStore(Path(directory) / "report.sqlite3"))
            service = CoordinatorReportService(
                policy_store, Path(directory) / "mappings.sqlite3", _Loopback(report)
            )

            first = service.submit("policy-parent", audience="非技术听众", slide_count=6)
            second = service.submit("policy-parent", audience="非技术听众", slide_count=6)

            self.assertEqual(first["mapping_id"], second["mapping_id"])
            self.assertEqual(first["report_artifact"]["business_status"], "draft_ready")
            self.assertEqual(
                policy_store.get_parent("policy-parent")["artifact"],
                _parent("policy-parent", "grounded")["artifact"],
            )

    def test_unavailable_policy_parent_is_propagated_without_report_draft(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            policy_store = SqliteJsonStore(Path(directory) / "coordinator.sqlite3")
            policy_store.save_parent(_parent("policy-unavailable", "tool_unavailable"))
            report = ReportAgentService(SqliteJsonStore(Path(directory) / "report.sqlite3"))
            service = CoordinatorReportService(
                policy_store, Path(directory) / "mappings.sqlite3", _Loopback(report)
            )

            mapping = service.submit("policy-unavailable", audience="非技术听众", slide_count=6)

            self.assertEqual(
                mapping["report_artifact"]["business_status"], "policy_artifact_not_accepted"
            )
            self.assertIsNone(mapping["report_artifact"]["draft"])


class _Loopback:
    def __init__(self, service: ReportAgentService) -> None:
        self._service = service

    def submit(self, request: object) -> dict[str, object]:
        return report_a2a_task(self._service.submit(request))


def _parent(task_id: str, business_status: str) -> dict[str, object]:
    return {
        "task_id": task_id,
        "context_id": "a4-session",
        "artifact_id": "policy-artifact",
        "a2a_status": "completed" if business_status == "grounded" else "failed",
        "business_status": business_status,
        "artifact": {
            "schema_version": "cityagent.policy-task.v1",
            "generation_path": "rag_answer",
            "business_status": business_status,
            "answer": "已验收政策结论。〔chunk-001〕" if business_status == "grounded" else None,
            "source_snapshot": [{"chunk_id": "chunk-001"}],
        },
        "remote_task_id": "policy-remote",
        "remote_context_id": "a4-session",
        "idempotency_key": task_id,
        "request": {
            "schema_version": "cityagent.policy-task.v1",
            "query": "测试",
            "city": "上海市",
            "session_id": "a4-session",
            "idempotency_key": task_id,
        },
        "artifact_history": [],
    }
