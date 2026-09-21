from __future__ import annotations

import json
from urllib.error import URLError

import pytest
from typing_extensions import Self

from urban_renewal_agent.domain.policy_decision_models import PolicyDecisionRequest
from urban_renewal_agent.infrastructure.policy_decision_adapters import (
    HttpPolicyEvidenceQuery,
    OpenAICompatiblePolicyDecisionModel,
    PolicyDecisionModelSettings,
    PolicyDecisionUnavailable,
)


def test_hybrid_adapter_reads_only_evidence_and_maps_safe_states() -> None:
    query = HttpPolicyEvidenceQuery(
        "http://rag.test", opener=lambda *_args, **_kwargs: _Response(_hybrid())
    )

    result = query.search(PolicyDecisionRequest(query="测试", city="上海市"))

    assert result.status == "grounded"
    assert result.evidence[0].evidence_id == "chunk-001"


def test_hybrid_adapter_never_treats_connection_failure_as_missing_evidence() -> None:
    query = HttpPolicyEvidenceQuery(
        "http://rag.test", opener=lambda *_args, **_kwargs: _raise_url_error()
    )

    result = query.search(PolicyDecisionRequest(query="测试", city="上海市"))

    assert result.status == "tool_unavailable"


def test_model_adapter_requires_dedicated_configuration_before_network_io() -> None:
    model = OpenAICompatiblePolicyDecisionModel(
        PolicyDecisionModelSettings("", "", "deepseek-flash", "base"),
        opener=lambda *_args, **_kwargs: pytest.fail("network must not be called"),
    )

    with pytest.raises(PolicyDecisionUnavailable, match="incomplete"):
        model.generate("prompt")


def test_model_adapter_keeps_provider_usage_without_exposing_credentials() -> None:
    payload = {
        "choices": [{"message": {"content": '{"decision":"refuse"}'}}],
        "usage": {"prompt_tokens": 12, "completion_tokens": 3},
    }
    model = OpenAICompatiblePolicyDecisionModel(
        PolicyDecisionModelSettings("secret", "https://model.test/v1", "base-model", "base"),
        opener=lambda *_args, **_kwargs: _Response(payload),
    )

    response = model.generate("prompt")

    assert response.model_id == "base-model"
    assert response.input_tokens == 12
    assert response.output_tokens == 3


class _Response:
    def __init__(self, payload: dict[str, object]) -> None:
        self._payload = payload
        self.status = 200

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def read(self) -> bytes:
        return json.dumps(self._payload).encode("utf-8")


def _raise_url_error() -> None:
    raise URLError("offline")


def _hybrid() -> dict[str, object]:
    return {
        "clarification_needed": False,
        "retrieval_mode": "hybrid",
        "message": "已找到依据。",
        "matches": [
            {
                "evidence": {
                    "chunk_id": "chunk-001",
                    "title": "测试资料",
                    "content": "测试依据。",
                    "file_hash": "a" * 64,
                }
            }
        ],
    }
