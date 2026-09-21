"""Failure-boundary tests for the public Agent-to-RAG HTTP adapter."""

from __future__ import annotations

import json

from urban_renewal_agent.agent.domain.models import PolicyQueryInput
from urban_renewal_agent.agent.infrastructure.http_policy_query import HttpPolicyQueryAdapter


def test_non_2xx_response_is_a_tool_failure_even_when_its_body_is_json() -> None:
    adapter = HttpPolicyQueryAdapter("http://rag.example.test", opener=_StatusOpener(503))

    result = adapter.query(_request())

    assert result.execution_status == "tool_unavailable"
    assert result.business_status is None
    assert result.diagnostics == {"http_status": 503}


def _request() -> PolicyQueryInput:
    return PolicyQueryInput(
        task_id="task-001",
        tool_call_id="call-001",
        query="公共服务设施政策依据",
        city="上海市",
        limit=3,
    )


class _StatusOpener:
    def __init__(self, status: int) -> None:
        self._status = status

    def __call__(self, request, *, timeout: float):
        body = json.dumps(
            {
                "status": "grounded",
                "answer": "不得把失败响应当作依据。",
                "message": "不应读取。",
                "retrieval_mode": "hybrid",
                "citations": [],
            },
            ensure_ascii=False,
        ).encode("utf-8")
        return _Response(self._status, body)


class _Response:
    def __init__(self, status: int, body: bytes) -> None:
        self.status = status
        self._body = body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        return None

    def read(self) -> bytes:
        return self._body
