"""F1 candidate-review promotion without allowing automatic approval."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from urban_renewal_agent.application.policy_training_data import load_policy_training_examples
from urban_renewal_agent.domain.policy_training_models import (
    as_object,
    as_string,
    reject_hidden_reasoning,
)

CANDIDATE_SCHEMA_VERSION = "cityagent.policy-training-candidate.v1"
TRAINING_SCHEMA_VERSION = "cityagent.policy-training-example.v1"


def promote_reviewed_candidates(
    source: Path, destination: Path, *, audit_destination: Path | None = None
) -> tuple[str, ...]:
    """Convert explicitly approved candidates, then revalidate the full F0 contract.

    The destination must not already exist.  This prevents a review operation from
    silently overwriting the frozen training dataset.
    """

    if destination.exists():
        raise FileExistsError(f"destination already exists: {destination}")
    if audit_destination is not None and audit_destination.exists():
        raise FileExistsError(f"audit destination already exists: {audit_destination}")
    source_bytes = source.read_bytes()
    try:
        source_text = source_bytes.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("candidate file must be valid UTF-8") from error
    rows: list[dict[str, object]] = []
    promotion_trace: list[dict[str, str]] = []
    for line_number, line in enumerate(source_text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            raw = json.loads(line)
            rows.append(_promoted_row(raw))
            promotion_trace.append(_promotion_trace(raw))
        except (TypeError, ValueError) as error:
            raise ValueError(f"invalid candidate at line {line_number}: {error}") from error
    if not rows:
        raise ValueError("candidate file must contain at least one approved row")
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        destination.write_text(
            "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows),
            encoding="utf-8",
        )
        examples = load_policy_training_examples(destination)
        if audit_destination is not None:
            audit_destination.parent.mkdir(parents=True, exist_ok=True)
            manifest = _promotion_manifest(source_bytes, promotion_trace)
            audit_destination.write_text(
                json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
    except Exception:
        destination.unlink(missing_ok=True)
        if audit_destination is not None:
            audit_destination.unlink(missing_ok=True)
        raise
    return tuple(example.id for example in examples)


def _promotion_trace(value: object) -> dict[str, str]:
    raw = as_object(value, "candidate")
    review = as_object(raw.get("review"), "review")
    return {
        "id": as_string(raw.get("id"), "id"),
        "split": as_string(raw.get("split"), "split"),
        "source_group": as_string(raw.get("source_group"), "source_group"),
        "reviewer": as_string(review.get("reviewer"), "review.reviewer"),
        "reviewed_at": as_string(review.get("reviewed_at"), "review.reviewed_at"),
    }


def _promotion_manifest(
    source_bytes: bytes, promotion_trace: list[dict[str, str]]
) -> dict[str, object]:
    return {
        "schema_version": "cityagent.policy-training-promotion.v1",
        "source_candidate_sha256": hashlib.sha256(source_bytes).hexdigest(),
        "promoted": promotion_trace,
    }


def _promoted_row(value: object) -> dict[str, object]:
    raw = as_object(value, "candidate")
    reject_hidden_reasoning(raw)
    if raw.get("schema_version") != CANDIDATE_SCHEMA_VERSION:
        raise ValueError("unsupported candidate schema_version")
    review = as_object(raw.get("review"), "review")
    if review.get("decision") != "approved":
        raise ValueError("candidate review.decision must be approved")
    as_string(review.get("reviewer"), "review.reviewer")
    as_string(review.get("reviewed_at"), "review.reviewed_at")
    required = {
        "id",
        "split",
        "source_group",
        "question_family",
        "input",
        "expected",
        "source_snapshot",
        "provenance",
    }
    if set(raw) != required | {"schema_version", "review"}:
        raise ValueError("candidate has unsupported fields")
    result = {key: raw[key] for key in required}
    result["schema_version"] = TRAINING_SCHEMA_VERSION
    result["review_status"] = "approved"
    return result
