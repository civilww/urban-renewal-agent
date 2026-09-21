"""Task-service behavior when its public policy tool is the RAG HTTP adapter."""

from __future__ import annotations

from urban_renewal_agent.agent.application.task_service import AgentTaskService
from urban_renewal_agent.agent.domain.models import TaskCreateRequest
from urban_renewal_agent.agent.infrastructure.http_policy_query import HttpPolicyQueryAdapter
from urban_renewal_agent.agent.infrastructure.sqlite_task_repository import SqliteTaskRepository


def test_invalid_rag_json_is_kept_distinct_from_an_evidence_gap(tmp_path) -> None:
    adapter = HttpPolicyQueryAdapter("http://rag.example.test", opener=_InvalidJsonOpener())
    service = AgentTaskService(SqliteTaskRepository(tmp_path / "tasks.sqlite3"), adapter)

    task = service.create(TaskCreateRequest(query="查询公共服务设施政策依据"))

    assert task.status == "failed"
    assert task.failure["category"] == "invalid_response"
    assert task.response is None


class _InvalidJsonOpener:
    def __call__(self, request, *, timeout: float):
        return _Response(b"not json")


class _Response:
    def __init__(self, body: bytes) -> None:
        self._body = body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        return None

    def read(self) -> bytes:
        return self._body
