from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from urban_renewal_agent.multi_agent.report_coordination import CoordinatorReportService
from urban_renewal_agent.multi_agent.report_service import ReportAgentService, report_a2a_task
from urban_renewal_agent.multi_agent.repository import SqliteJsonStore


def test_terminal_report_revision_creates_linked_new_mapping_without_mutating_original() -> None:
    with tempfile.TemporaryDirectory() as directory:
        parent_store = SqliteJsonStore(Path(directory) / "coordinator.sqlite3")
        parent_store.save_parent(_parent())
        report = ReportAgentService(SqliteJsonStore(Path(directory) / "report.sqlite3"))
        service = CoordinatorReportService(
            parent_store, Path(directory) / "mappings.sqlite3", _Client(report)
        )
        with pytest.raises(LookupError, match="missing"):
            service.submit(
                "policy-parent", audience="非技术听众", slide_count=6, revision_of="missing"
            )

        original = service.submit("policy-parent", audience="非技术听众", slide_count=6)
        revision = service.submit(
            "policy-parent",
            audience="项目审查组",
            slide_count=7,
            revision_of=str(original["mapping_id"]),
        )
        replay = service.submit(
            "policy-parent",
            audience="项目审查组",
            slide_count=7,
            revision_of=str(original["mapping_id"]),
        )

        assert revision["mapping_id"] != original["mapping_id"]
        assert revision["supersedes_mapping_id"] == original["mapping_id"]

        assert replay["mapping_id"] == revision["mapping_id"]
        assert service.get(str(original["mapping_id"])) == original


class _Client:
    def __init__(self, service: ReportAgentService) -> None:
        self._service = service

    def submit(self, request: object) -> dict[str, object]:
        return report_a2a_task(self._service.submit(request))


def _parent() -> dict[str, object]:
    return {
        "task_id": "policy-parent",
        "context_id": "revision-session",
        "artifact_id": "policy-artifact",
        "a2a_status": "completed",
        "business_status": "grounded",
        "remote_task_id": "policy-remote",
        "remote_context_id": "revision-session",
        "idempotency_key": "policy-parent",
        "artifact_history": [],
        "request": {},
        "artifact": {
            "schema_version": "cityagent.policy-task.v1",
            "generation_path": "rag_answer",
            "business_status": "grounded",
            "answer": "可核验结论。〔chunk-001〕",
            "source_snapshot": [{"chunk_id": "chunk-001"}],
        },
    }
