"""Versioned, non-generative contracts for the M1 A2A policy path."""

from __future__ import annotations

from dataclasses import dataclass

from urban_renewal_agent.agent.domain.models import PolicyQueryResult
from urban_renewal_agent.domain.policy_decision_models import PolicyDecisionResult

A2A_PROTOCOL_VERSION = "1.0"
POLICY_TASK_SCHEMA_VERSION = "cityagent.policy-task.v1"


@dataclass(frozen=True)
class PolicyTaskRequest:
    """The only user payload accepted by the policy-agent task path."""

    query: str
    city: str
    session_id: str
    idempotency_key: str
    file_hint: str | None = None

    @classmethod
    def from_dict(cls, payload: object) -> PolicyTaskRequest:
        """Validate an untrusted A2A data part before passing it to a tool."""

        if not isinstance(payload, dict):
            raise TypeError("cityagent payload must be an object")
        allowed = {"schema_version", "query", "city", "session_id", "idempotency_key", "file_hint"}
        if set(payload) - allowed:
            raise ValueError("cityagent payload has unsupported fields")
        if payload.get("schema_version") != POLICY_TASK_SCHEMA_VERSION:
            raise ValueError("unsupported cityagent payload version")
        values = {
            name: payload.get(name) for name in ("query", "city", "session_id", "idempotency_key")
        }
        if not all(isinstance(value, str) and value.strip() for value in values.values()):
            raise ValueError(
                "query, city, session_id and idempotency_key must be non-empty strings"
            )
        file_hint = payload.get("file_hint")
        if file_hint is not None and not isinstance(file_hint, str):
            raise ValueError("file_hint must be a string when supplied")
        return cls(
            query=str(values["query"]).strip(),
            city=str(values["city"]).strip(),
            session_id=str(values["session_id"]).strip(),
            idempotency_key=str(values["idempotency_key"]).strip(),
            file_hint=file_hint.strip()
            if isinstance(file_hint, str) and file_hint.strip()
            else None,
        )

    def to_dict(self) -> dict[str, str]:
        """Return the versioned public payload without local storage details."""

        result = {
            "schema_version": POLICY_TASK_SCHEMA_VERSION,
            "query": self.query,
            "city": self.city,
            "session_id": self.session_id,
            "idempotency_key": self.idempotency_key,
        }
        if self.file_hint:
            result["file_hint"] = self.file_hint
        return result


def artifact_from_policy_result(result: PolicyQueryResult) -> tuple[str, str, dict[str, object]]:
    """Map a RAG result without adding claims or selecting a model path."""

    if result.execution_status != "completed":
        return "failed", "tool_unavailable", _artifact("tool_unavailable", result)
    business_status = result.business_status or "unexpected_policy_result"
    if business_status == "clarification_needed":
        return "input-required", business_status, _artifact(business_status, result)
    if business_status == "citation_validation_failed":
        return "failed", business_status, _artifact(business_status, result)
    if business_status in {"grounded", "insufficient_evidence", "model_unavailable"}:
        return "completed", business_status, _artifact(business_status, result)
    return "failed", "unexpected_policy_result", _artifact("unexpected_policy_result", result)


def _artifact(business_status: str, result: PolicyQueryResult) -> dict[str, object]:
    """Build the immutable policy artifact and suppress intercepted text."""

    answer = (
        result.answer
        if business_status not in {"citation_validation_failed", "tool_unavailable"}
        else None
    )
    return {
        "schema_version": POLICY_TASK_SCHEMA_VERSION,
        "generation_path": "rag_answer",
        "business_status": business_status,
        "answer": answer,
        "message": result.message,
        "claims": [],
        "source_snapshot": [dict(item) for item in result.source_snapshot],
        "retrieval_mode": result.retrieval_mode,
    }


def artifact_from_policy_decision(
    result: PolicyDecisionResult,
) -> tuple[str, str, dict[str, object]]:
    """Adapt an F2 result into the stable M1/A4 policy artifact contract."""

    business_status = result.business_status
    a2a_status = {
        "clarification_needed": "input-required",
        "grounded": "completed",
        "insufficient_evidence": "completed",
    }.get(business_status, "failed")
    source_snapshot = [
        _decision_source_snapshot(item)
        for item in result.artifact.get("source_snapshot", [])
        if isinstance(item, dict)
    ]
    claims = [dict(item) for item in result.artifact.get("claims", []) if isinstance(item, dict)]
    return (
        a2a_status,
        business_status,
        {
            "schema_version": POLICY_TASK_SCHEMA_VERSION,
            "generation_path": "policy_decision_model",
            "business_status": business_status,
            "answer": _render_decision_answer(claims) if business_status == "grounded" else None,
            "message": str(result.artifact.get("message", "政策决策未产生可展示结果。")),
            "claims": claims if business_status == "grounded" else [],
            "source_snapshot": source_snapshot,
            "retrieval_mode": result.artifact.get("retrieval_mode"),
            "model_audit": _safe_model_audit(result.audit),
        },
    )


def _decision_source_snapshot(item: dict[str, object]) -> dict[str, object]:
    """Expose source identity and map evidence IDs to A4's chunk ID vocabulary."""

    evidence_id = item.get("evidence_id")
    result = {
        key: item[key]
        for key in ("evidence_id", "title", "file_hash")
        if isinstance(item.get(key), str)
    }
    if isinstance(evidence_id, str) and evidence_id.strip():
        result["chunk_id"] = evidence_id
    return result


def _render_decision_answer(claims: list[dict[str, object]]) -> str:
    return "\n".join(
        f"{index}. {claim['text']}〔{', '.join(claim['citation_ids'])}〕"
        for index, claim in enumerate(claims, start=1)
        if isinstance(claim.get("text"), str) and isinstance(claim.get("citation_ids"), list)
    )


def _safe_model_audit(audit: dict[str, object]) -> dict[str, object]:
    allowed = {
        "generation_path",
        "model_called",
        "model_id",
        "adapter_id",
        "prompt_version",
        "prompt_sha256",
        "usage_status",
        "budget_status",
        "input_tokens",
        "output_tokens",
        "safety_reason",
    }

    return {
        key: value
        for key, value in audit.items()
        if key in allowed and isinstance(value, (str, int, bool))
    }


def a2a_task_dict(record: dict[str, object]) -> dict[str, object]:
    """Render one stored record as a compact A2A REST Task response."""

    state = {
        "submitted": "TASK_STATE_SUBMITTED",
        "working": "TASK_STATE_WORKING",
        "completed": "TASK_STATE_COMPLETED",
        "failed": "TASK_STATE_FAILED",
        "cancelled": "TASK_STATE_CANCELED",
        "input-required": "TASK_STATE_INPUT_REQUIRED",
    }[str(record["a2a_status"])]
    artifact = dict(record["artifact"])
    return {
        "id": record["task_id"],
        "contextId": record["context_id"],
        "status": {"state": state},
        "artifacts": [
            {
                "artifactId": record["artifact_id"],
                "name": POLICY_TASK_SCHEMA_VERSION,
                "parts": [{"data": artifact}],
            }
        ],
        "metadata": {
            "businessStatus": record["business_status"],
            "generationPath": artifact["generation_path"],
            "parentTaskId": record.get("parent_task_id"),
        },
    }
