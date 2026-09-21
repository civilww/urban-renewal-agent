"""Public-contract tests for the Agent-to-RAG HTTP adapter."""

from __future__ import annotations

import json

from urban_renewal_agent.agent.domain.models import PolicyQueryInput
from urban_renewal_agent.agent.infrastructure.http_policy_query import HttpPolicyQueryAdapter


def test_maps_a_grounded_rag_answer_and_preserves_public_source_cards() -> None:
    opener = _FakeOpener(
        {
            "query": "公共服务设施政策依据",
            "status": "grounded",
            "answer": "应合理配置设施。〔chunk-001〕",
            "message": "回答已校验。",
            "retrieval_mode": "hybrid",
            "citations": [{"chunk_id": "chunk-001", "title": "模拟依据", "city": "上海市"}],
        }
    )
    adapter = HttpPolicyQueryAdapter("http://rag.example.test", opener=opener)

    result = adapter.query(_request())

    assert opener.request.full_url == (
        "http://rag.example.test/answer?query=%E5%85%AC%E5%85%B1%E6%9C%8D%E5%8A%A1"
        "%E8%AE%BE%E6%96%BD%E6%94%BF%E7%AD%96%E4%BE%9D%E6%8D%AE&city=%E4%B8%8A%E6%B5%B7%E5%B8%82&limit=3"
    )
    assert result.execution_status == "completed"
    assert result.business_status == "grounded"
    assert result.answer == "应合理配置设施。〔chunk-001〕"
    assert result.source_snapshot == ({"chunk_id": "chunk-001", "title": "模拟依据", "city": "上海市"},)


def _request() -> PolicyQueryInput:
    return PolicyQueryInput(
        task_id="task-001",
        tool_call_id="call-001",
        query="公共服务设施政策依据",
        city="上海市",
        limit=3,
    )


class _FakeOpener:
    def __init__(self, payload: dict[str, object]) -> None:
        self._payload = payload
        self.request = None

    def __call__(self, request, *, timeout: float):
        self.request = request
        return _FakeResponse(json.dumps(self._payload, ensure_ascii=False).encode("utf-8"))


class _FakeResponse:
    status = 200

    def __init__(self, body: bytes) -> None:
        self._body = body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        return None

    def read(self) -> bytes:
        return self._body
