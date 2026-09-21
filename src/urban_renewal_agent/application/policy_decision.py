"""Deep F2 module: pure evidence retrieval, one model call, and strict output validation."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Protocol

from urban_renewal_agent.domain.policy_decision_models import (
    PolicyDecisionRequest,
    PolicyDecisionResult,
    PolicyEvidence,
    PolicyEvidenceResult,
    PolicyModelResponse,
)

_PATH = "policy_decision_model"
_PROMPT_VERSION = "cityagent.policy-decision-prompt.v1"
_SAFE_STATUSES = {"clarification_needed", "insufficient_evidence", "tool_unavailable"}


class PolicyEvidenceQuery(Protocol):
    """Read only the current request's evidence; never expose arbitrary data access."""

    def search(self, request: PolicyDecisionRequest) -> PolicyEvidenceResult: ...


class PolicyDecisionModel(Protocol):
    """Return one untrusted structured-decision payload for fixed evidence."""

    def generate(self, prompt: str) -> PolicyModelResponse: ...


@dataclass(frozen=True)
class PolicyDecisionLimits:
    """One model call and fixed per-call token ceilings for comparable runs."""

    max_model_calls: int = 1
    max_input_tokens: int = 4000
    max_output_tokens: int = 800


class PolicyDecisionService:
    """Hide retrieval, prompt, model and validation complexity behind ``decide``."""

    def __init__(
        self,
        evidence_query: PolicyEvidenceQuery,
        model: PolicyDecisionModel,
        *,
        limits: PolicyDecisionLimits | None = None,
    ) -> None:
        self._evidence_query = evidence_query
        self._model = model
        self._limits = limits or PolicyDecisionLimits()
        if self._limits.max_model_calls != 1:
            raise ValueError("PolicyDecisionService requires exactly one model call")
        if self._limits.max_input_tokens < 1 or self._limits.max_output_tokens < 1:
            raise ValueError("policy decision token limits must be positive")

    def decide(self, request: PolicyDecisionRequest) -> PolicyDecisionResult:
        """Return a safe decision without exposing invalid model text to callers."""

        evidence_result = self._evidence_query.search(request)
        if evidence_result.status in _SAFE_STATUSES:
            return _retrieval_result(evidence_result)
        if evidence_result.status != "grounded" or not evidence_result.evidence:
            return _safe_failure(
                "tool_unavailable", evidence_result, "unexpected evidence response"
            )

        prompt = build_policy_decision_prompt(request, evidence_result.evidence)
        try:
            response = self._model.generate(prompt)
        except RuntimeError:
            return _safe_failure("model_unavailable", evidence_result, "model request failed")
        usage = _usage(response, self._limits)
        if usage["budget_status"] == "exceeded":
            return _safe_failure(
                "model_budget_exhausted", evidence_result, "model token budget exceeded", usage
            )
        return _validated_result(response, evidence_result, prompt, usage)


def build_policy_decision_prompt(
    request: PolicyDecisionRequest, evidence: tuple[PolicyEvidence, ...]
) -> str:
    """Build a fixed, source-only prompt with no tool or filesystem authority."""

    sources = "\n\n".join(
        f"证据 ID：{item.evidence_id}\n标题：{item.title}\n内容：{item.content}"
        for item in evidence
    )
    return f"""你是城市规划政策分析模型。只能使用下列当前证据，不得使用记忆、外部知识、工具、文件或链接。

你必须只返回一个 JSON 对象，且只能为以下两种之一：
{{"decision":"answer","claims":[{{"text":"简明、可核验的结论","citation_ids":["当前证据ID"]}}]}}
{{"decision":"clarify"}}
{{"decision":"refuse"}}

规则：answer 必须含 1 至 3 个 claims；每条只能引用下列证据 ID。资料不足或问题不明确时选 clarify 或 refuse，不得编造事实。
问题：{request.query}\n城市：{request.city}\n\n当前证据：\n{sources}"""


def _retrieval_result(evidence_result: PolicyEvidenceResult) -> PolicyDecisionResult:
    return PolicyDecisionResult(
        business_status=evidence_result.status,
        artifact=_artifact(evidence_result, claims=[]),
        audit={"generation_path": _PATH, "model_called": False, "usage_status": "not_applicable"},
    )


def _safe_failure(
    status: str,
    evidence_result: PolicyEvidenceResult,
    reason: str,
    usage: dict[str, object] | None = None,
) -> PolicyDecisionResult:
    audit: dict[str, object] = {
        "generation_path": _PATH,
        "model_called": True,
        "safety_reason": reason,
        "usage_status": "unavailable",
    }
    if usage is not None:
        audit.update(usage)
    return PolicyDecisionResult(
        status, _artifact_for_status(status, evidence_result, claims=[]), audit
    )


def _validated_result(
    response: PolicyModelResponse,
    evidence_result: PolicyEvidenceResult,
    prompt: str,
    usage: dict[str, object],
) -> PolicyDecisionResult:
    audit = {
        "generation_path": _PATH,
        "model_called": True,
        "model_id": response.model_id,
        "adapter_id": response.adapter_id,
        "prompt_version": _PROMPT_VERSION,
        "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        **usage,
    }
    try:
        raw = json.loads(response.text)
        if not isinstance(raw, dict):
            raise TypeError("decision must be an object")
        decision = raw.get("decision")
        if decision == "answer":
            claims = _claims(raw, {item.evidence_id for item in evidence_result.evidence})
            return PolicyDecisionResult("grounded", _artifact(evidence_result, claims), audit)
        if decision == "clarify" and set(raw) == {"decision"}:
            return PolicyDecisionResult(
                "clarification_needed",
                _artifact_for_status("clarification_needed", evidence_result, []),
                audit,
            )
        if decision == "refuse" and set(raw) == {"decision"}:
            return PolicyDecisionResult(
                "insufficient_evidence",
                _artifact_for_status("insufficient_evidence", evidence_result, []),
                audit,
            )
        raise ValueError("unsupported decision")
    except (TypeError, ValueError, json.JSONDecodeError):
        audit["safety_reason"] = "invalid_model_decision"
        return PolicyDecisionResult(
            "citation_validation_failed",
            _artifact_for_status("citation_validation_failed", evidence_result, []),
            audit,
        )


def _claims(raw: dict[str, object], allowed_ids: set[str]) -> list[dict[str, object]]:
    if set(raw) != {"decision", "claims"} or not isinstance(raw["claims"], list):
        raise ValueError("answer decision has an invalid shape")
    claims = raw["claims"]
    if not 1 <= len(claims) <= 3:
        raise ValueError("answer decision has an invalid number of claims")
    validated: list[dict[str, object]] = []
    for claim in claims:
        if not isinstance(claim, dict) or set(claim) != {"text", "citation_ids"}:
            raise ValueError("claim has an invalid shape")
        text, citation_ids = claim["text"], claim["citation_ids"]
        if not isinstance(text, str) or not text.strip() or not isinstance(citation_ids, list):
            raise ValueError("claim content is invalid")
        ids = list(dict.fromkeys(item.strip() for item in citation_ids if isinstance(item, str)))
        if not ids or len(ids) != len(citation_ids) or set(ids) - allowed_ids:
            raise ValueError("claim cites an unknown evidence ID")
        validated.append({"text": text.strip(), "citation_ids": ids})
    return validated


def _artifact(
    evidence_result: PolicyEvidenceResult, claims: list[dict[str, object]]
) -> dict[str, object]:
    return {
        "schema_version": "cityagent.policy-decision.v1",
        "generation_path": _PATH,
        "business_status": evidence_result.status,
        "claims": claims,
        "source_snapshot": [
            {
                "evidence_id": item.evidence_id,
                "title": item.title,
                "file_hash": item.file_hash,
            }
            for item in evidence_result.evidence
        ],
        "retrieval_mode": evidence_result.retrieval_mode,
        "message": evidence_result.message,
    }


def _artifact_for_status(
    status: str, evidence_result: PolicyEvidenceResult, claims: list[dict[str, object]]
) -> dict[str, object]:
    return _artifact(
        PolicyEvidenceResult(
            status,
            evidence_result.message,
            evidence_result.evidence,
            evidence_result.retrieval_mode,
        ),
        claims,
    )


def _usage(response: PolicyModelResponse, limits: PolicyDecisionLimits) -> dict[str, object]:
    if response.input_tokens is None or response.output_tokens is None:
        return {"usage_status": "usage_unavailable", "budget_status": "not_evaluated"}
    if response.input_tokens < 0 or response.output_tokens < 0:
        return {"usage_status": "invalid", "budget_status": "exceeded"}
    return {
        "usage_status": "reported",
        "input_tokens": response.input_tokens,
        "output_tokens": response.output_tokens,
        "budget_status": (
            "exceeded"
            if response.input_tokens > limits.max_input_tokens
            or response.output_tokens > limits.max_output_tokens
            else "within_limit"
        ),
    }
