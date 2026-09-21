"""Data contracts for F0 policy-Agent examples without hidden reasoning traces."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class PolicyTrainingExample:
    """One reviewed, source-bounded action or answer target for F0."""

    id: str
    split: str
    source_group: str
    question_family: str
    review_status: str
    input: dict[str, object]
    expected: dict[str, object]
    source_snapshot: tuple[dict[str, str], ...]
    provenance: dict[str, str]

    def public_dict(self) -> dict[str, object]:
        """Return JSON-safe content without adding runtime or credential state."""

        return {
            "id": self.id,
            "split": self.split,
            "source_group": self.source_group,
            "question_family": self.question_family,
            "review_status": self.review_status,
            "input": self.input,
            "expected": self.expected,
            "source_snapshot": list(self.source_snapshot),
            "provenance": self.provenance,
        }


def as_object(value: object, field: str) -> dict[str, object]:
    """Accept only JSON objects at a contract boundary."""

    if not isinstance(value, dict):
        raise TypeError(f"{field} must be an object")
    return dict(value)


def as_string(value: object, field: str) -> str:
    """Require a non-empty string without silently coercing model data."""

    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value.strip()


def as_string_list(value: object, field: str) -> tuple[str, ...]:
    """Require a non-empty JSON string list."""

    if not isinstance(value, list) or not value:
        raise ValueError(f"{field} must be a non-empty list")
    return tuple(as_string(item, field) for item in value)


def as_snapshot(value: object) -> tuple[dict[str, str], ...]:
    """Normalize source entries while preserving only explicit audit fields."""

    if not isinstance(value, list) or not value:
        raise ValueError("source_snapshot must be a non-empty list")
    rows: list[dict[str, str]] = []
    known_evidence_ids: set[str] = set()
    for index, item in enumerate(value, start=1):
        row = as_object(item, f"source_snapshot[{index}]")
        evidence_id = as_string(row.get("evidence_id"), f"source_snapshot[{index}].evidence_id")
        if evidence_id in known_evidence_ids:
            raise ValueError(f"duplicate evidence_id: {evidence_id}")
        known_evidence_ids.add(evidence_id)
        rows.append(
            {
                "evidence_id": evidence_id,
                "document_id": as_string(
                    row.get("document_id"), f"source_snapshot[{index}].document_id"
                ),
                "file_hash": as_string(row.get("file_hash"), f"source_snapshot[{index}].file_hash"),
            }
        )
    return tuple(rows)


def reject_hidden_reasoning(value: Any) -> None:
    """Reject hidden-thought fields at every nested level of untrusted JSON."""

    forbidden = {"reasoning", "chain_of_thought", "thought", "scratchpad"}
    if isinstance(value, dict):
        for key, nested in value.items():
            if str(key).lower() in forbidden:
                raise ValueError("training example must not contain hidden reasoning fields")
            reject_hidden_reasoning(nested)
    elif isinstance(value, list):
        for nested in value:
            reject_hidden_reasoning(nested)
