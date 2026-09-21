"""Safety behavior across the public RAG HTTP and Agent task seams."""

from __future__ import annotations

import json

from urban_renewal_agent.agent.application.task_service import AgentTaskService
from urban_renewal_agent.agent.domain.models import TaskCreateRequest
from urban_renewal_agent.agent.infrastructure.http_policy_query import HttpPolicyQueryAdapter
from urban_renewal_agent.agent.infrastructure.sqlite_task_repository import SqliteTaskRepository


def test_http_citation_validation_failure_never_persists_its_answer_text(tmp_path) -> None:
    adapter = HttpPolicyQueryAdapter("http://rag.example.test", opener=_CitationFailureOpener())
    service = AgentTaskService(SqliteTaskRepository(tmp_path / "tasks.sqlite3"), adapter)

    task = service.create(TaskCreateRequest(query="查询公共服务设施政策依据"))

    assert task.status == "failed"
    assert task.failure["category"] == "citation_validation_failed"
    assert "被拦截的模型正文" not in str(task.to_dict())


class _CitationFailureOpener:
    def __call__(self, request, *, timeout: float):
        return _Response(
            json.dumps(
                {
                    "query": "公共服务设施政策依据",
                    "status": "citation_validation_failed",
                    "answer": "被拦截的模型正文",
                    "message": "引用编号不合法。",
                    "retrieval_mode": "hybrid",
                    "citations": [{"chunk_id": "chunk-001", "title": "模拟依据"}],
                },
                ensure_ascii=False,
            ).encode("utf-8")
        )


class _Response:
    status = 200

    def __init__(self, body: bytes) -> None:
        self._body = body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        return None

    def read(self) -> bytes:
        return self._body
