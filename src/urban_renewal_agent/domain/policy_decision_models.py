"""Contracts for the F2 pure-evidence policy decision path."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PolicyEvidence:
    """One evidence card supplied to the decision model for this call only."""

    evidence_id: str
    title: str
    content: str
    file_hash: str


@dataclass(frozen=True)
class PolicyEvidenceResult:
    """A safe retrieval outcome before a model is considered."""

    status: str
    message: str
    evidence: tuple[PolicyEvidence, ...]
    retrieval_mode: str | None


@dataclass(frozen=True)
class PolicyDecisionRequest:
    """The only caller-controlled data accepted by the policy decision module."""

    query: str
    city: str


@dataclass(frozen=True)
class PolicyModelResponse:
    """One adapter response with optional provider-reported usage."""

    text: str
    model_id: str
    adapter_id: str
    input_tokens: int | None = None
    output_tokens: int | None = None


@dataclass(frozen=True)
class PolicyDecisionResult:
    """Safe artifact and non-sensitive audit metadata for one decision request."""

    business_status: str
    artifact: dict[str, object]
    audit: dict[str, object]
