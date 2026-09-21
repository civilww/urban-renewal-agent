"""Persistence tests for the isolated A4 Report Agent task service."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from urban_renewal_agent.multi_agent.report_contracts import (
    REPORT_TASK_SCHEMA_VERSION,
    ReportTaskRequest,
)
from urban_renewal_agent.multi_agent.report_service import ReportAgentService, report_a2a_task
from urban_renewal_agent.multi_agent.repository import SqliteJsonStore


class ReportAgentServiceTests(unittest.TestCase):
    def test_idempotent_grounded_draft_is_persisted_without_file_output(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            service = ReportAgentService(SqliteJsonStore(Path(directory) / "report.sqlite3"))
            request = _request("report-idempotency")

            first = service.submit(request)
            second = service.submit(request)

            self.assertEqual(first["task_id"], second["task_id"])
            self.assertEqual(first["business_status"], "draft_ready")
            self.assertEqual(report_a2a_task(first)["status"]["state"], "TASK_STATE_COMPLETED")
            self.assertEqual(service.get(str(first["task_id"]))["artifact"], first["artifact"])

    def test_unaccepted_policy_result_is_persisted_as_failed_without_draft(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            service = ReportAgentService(SqliteJsonStore(Path(directory) / "report.sqlite3"))
            request = _request("report-failed")
            request = ReportTaskRequest.from_dict(
                {
                    **request.to_dict(),
                    "policy_artifact": {
                        **request.policy_artifact,
                        "business_status": "tool_unavailable",
                    },
                }
            )

            task = service.submit(request)

            self.assertEqual(task["a2a_status"], "failed")
            self.assertIsNone(task["artifact"]["draft"])


def _request(idempotency_key: str) -> ReportTaskRequest:
    return ReportTaskRequest.from_dict(
        {
            "schema_version": REPORT_TASK_SCHEMA_VERSION,
            "policy_artifact": {
                "schema_version": "cityagent.policy-task.v1",
                "generation_path": "rag_answer",
                "business_status": "grounded",
                "answer": "依据正文。〔chunk-001〕",
                "source_snapshot": [{"chunk_id": "chunk-001"}],
            },
            "audience": "非技术听众",
            "slide_count": 6,
            "session_id": "a4-session",
            "idempotency_key": idempotency_key,
        }
    )
