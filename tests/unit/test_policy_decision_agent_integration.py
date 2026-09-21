from __future__ import annotations

import tempfile
from pathlib import Path

from urban_renewal_agent.application.policy_decision import PolicyDecisionService
from urban_renewal_agent.domain.policy_decision_models import (
    PolicyDecisionRequest,
    PolicyEvidence,
    PolicyEvidenceResult,
    PolicyModelResponse,
)
from urban_renewal_agent.multi_agent.contracts import PolicyTaskRequest
from urban_renewal_agent.multi_agent.report_contracts import ReportTaskRequest, render_report_draft
from urban_renewal_agent.multi_agent.repository import SqliteJsonStore
from urban_renewal_agent.multi_agent.services import PolicyAgentService


def test_decision_path_creates_a4_accepted_grounded_artifact() -> None:
    with tempfile.TemporaryDirectory() as directory:
        service = _service(Path(directory), _Model(_answer("evidence-001")))

        task = service.submit(_request(), remote_task_id="decision-001")

    artifact = task["artifact"]
    assert task["a2a_status"] == "completed"
    assert task["business_status"] == "grounded"
    assert task["model_call_count"] == 1
    assert artifact["generation_path"] == "policy_decision_model"
    assert artifact["answer"] == "1. 已核验结论。〔evidence-001〕"
    assert artifact["source_snapshot"] == [
        {
            "evidence_id": "evidence-001",
            "title": "测试资料",
            "file_hash": "a" * 64,
            "chunk_id": "evidence-001",
        }
    ]
    report_status, _ = render_report_draft(_report_request(artifact))
    assert report_status == "draft_ready"


def test_invalid_model_output_is_failed_without_untrusted_text() -> None:
    with tempfile.TemporaryDirectory() as directory:
        service = _service(Path(directory), _Model("this must never be exposed"))

        task = service.submit(_request(), remote_task_id="decision-002")

    artifact = task["artifact"]
    assert task["a2a_status"] == "failed"
    assert task["business_status"] == "citation_validation_failed"
    assert artifact["answer"] is None
    assert artifact["claims"] == []
    assert "this must never be exposed" not in str(artifact)
    assert artifact["model_audit"]["safety_reason"] == "invalid_model_decision"


def test_model_clarification_cannot_spend_a_second_model_call_on_resume() -> None:
    with tempfile.TemporaryDirectory() as directory:
        model = _Model('{"decision":"clarify"}')
        service = _service(Path(directory), model)
        first = service.submit(_request(), remote_task_id="decision-003")
        resumed = service.submit(_request(), remote_task_id="decision-003")

    assert first["a2a_status"] == "input-required"
    assert resumed["business_status"] == "model_budget_exhausted"
    assert model.calls == 1


def _service(directory: Path, model: _Model) -> PolicyAgentService:
    return PolicyAgentService(
        SqliteJsonStore(directory / "policy.sqlite3"),
        decision_service=PolicyDecisionService(_Evidence(), model),
    )


def _request() -> PolicyTaskRequest:
    return PolicyTaskRequest("测试问题", "上海市", "session-001", "idem-001")


def _report_request(artifact: dict[str, object]) -> ReportTaskRequest:
    return ReportTaskRequest(artifact, "评审", 6, "session-001", "report-idem")


class _Evidence:
    def search(self, request: PolicyDecisionRequest) -> PolicyEvidenceResult:
        return PolicyEvidenceResult("grounded", "已获取证据。", (_card(),), "hybrid")


class _Model:
    def __init__(self, text: str) -> None:
        self._text = text
        self.calls = 0

    def generate(self, prompt: str) -> PolicyModelResponse:
        self.calls += 1
        return PolicyModelResponse(self._text, "fake-model", "fake-adapter", 10, 5)


def _answer(evidence_id: str) -> str:
    return (
        '{"decision":"answer","claims":['
        '{"text":"已核验结论。","citation_ids":["' + evidence_id + '"]}]}'
    )


def _card() -> PolicyEvidence:
    return PolicyEvidence("evidence-001", "测试资料", "测试文本。", "a" * 64)
