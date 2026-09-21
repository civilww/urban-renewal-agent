from __future__ import annotations

from urban_renewal_agent.application.policy_decision import PolicyDecisionService
from urban_renewal_agent.domain.policy_decision_models import (
    PolicyDecisionRequest,
    PolicyEvidence,
    PolicyEvidenceResult,
    PolicyModelResponse,
)


def test_model_answer_is_grounded_only_with_current_evidence_ids() -> None:
    model = _Model(
        '{"decision":"answer","claims":[{"text":"已核验结论。","citation_ids":["evidence-1"]}]}'
    )
    service = PolicyDecisionService(_Evidence("grounded"), model)

    result = service.decide(_request())

    assert result.business_status == "grounded"
    assert result.artifact["generation_path"] == "policy_decision_model"
    assert result.artifact["claims"] == [{"text": "已核验结论。", "citation_ids": ["evidence-1"]}]
    assert result.audit["model_called"] is True
    assert model.calls == 1


def test_unknown_citation_or_invalid_json_is_never_exposed() -> None:
    for text in (
        "not-json",
        '{"decision":"answer","claims":[{"text":"x","citation_ids":["other"]}]}',
    ):
        model = _Model(text)
        result = PolicyDecisionService(_Evidence("grounded"), model).decide(_request())

        assert result.business_status == "citation_validation_failed"
        assert result.artifact["claims"] == []
        assert result.audit["safety_reason"] == "invalid_model_decision"


def test_safe_retrieval_states_do_not_call_model() -> None:
    for status in ("clarification_needed", "insufficient_evidence", "tool_unavailable"):
        model = _Model('{"decision":"refuse"}')
        result = PolicyDecisionService(_Evidence(status), model).decide(_request())

        assert result.business_status == status
        assert result.audit["model_called"] is False
        assert model.calls == 0


def test_budget_exceeded_is_safe_and_keeps_no_model_claims() -> None:
    model = _Model('{"decision":"refuse"}', input_tokens=4001, output_tokens=1)
    result = PolicyDecisionService(_Evidence("grounded"), model).decide(_request())

    assert result.business_status == "model_budget_exhausted"
    assert result.artifact["claims"] == []
    assert result.audit["budget_status"] == "exceeded"


class _Evidence:
    def __init__(self, status: str) -> None:
        self._status = status

    def search(self, request: PolicyDecisionRequest) -> PolicyEvidenceResult:
        evidence = (_card(),) if self._status == "grounded" else ()
        return PolicyEvidenceResult(self._status, "安全测试状态。", evidence, "hybrid")


class _Model:
    def __init__(
        self, text: str, *, input_tokens: int | None = 10, output_tokens: int | None = 5
    ) -> None:
        self._text = text
        self._input_tokens = input_tokens
        self._output_tokens = output_tokens
        self.calls = 0

    def generate(self, prompt: str) -> PolicyModelResponse:
        self.calls += 1
        assert "证据 ID：evidence-1" in prompt
        return PolicyModelResponse(
            text=self._text,
            model_id="fake-base",
            adapter_id="fake",
            input_tokens=self._input_tokens,
            output_tokens=self._output_tokens,
        )


def _request() -> PolicyDecisionRequest:
    return PolicyDecisionRequest(query="测试问题", city="上海市")


def _card() -> PolicyEvidence:
    return PolicyEvidence(
        evidence_id="evidence-1",
        title="测试资料",
        content="可核验的测试文本。",
        file_hash="a" * 64,
    )
