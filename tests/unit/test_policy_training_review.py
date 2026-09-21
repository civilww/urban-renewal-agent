from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from urban_renewal_agent.application.policy_training_review import promote_reviewed_candidates


def test_explicitly_approved_candidate_is_revalidated_and_promoted(tmp_path: Path) -> None:
    candidate_path = tmp_path / "candidate.jsonl"
    destination = tmp_path / "training.jsonl"
    candidate_path.write_text(json.dumps(_candidate()) + "\n", encoding="utf-8")

    ids = promote_reviewed_candidates(candidate_path, destination)

    promoted = json.loads(destination.read_text(encoding="utf-8"))
    assert ids == ("review-candidate-001",)
    assert promoted["schema_version"] == "cityagent.policy-training-example.v1"
    assert promoted["review_status"] == "approved"
    assert "review" not in promoted


def test_pending_candidate_and_existing_destination_are_rejected(tmp_path: Path) -> None:
    candidate_path = tmp_path / "candidate.jsonl"
    candidate = _candidate()
    candidate["review"]["decision"] = "pending"
    candidate_path.write_text(json.dumps(candidate) + "\n", encoding="utf-8")

    with pytest.raises(ValueError, match="decision must be approved"):
        promote_reviewed_candidates(candidate_path, tmp_path / "training.jsonl")

    destination = tmp_path / "exists.jsonl"
    destination.write_text("do not overwrite", encoding="utf-8")
    with pytest.raises(FileExistsError, match="destination already exists"):
        promote_reviewed_candidates(candidate_path, destination)


def test_optional_promotion_manifest_preserves_review_trace_without_training_content(
    tmp_path: Path,
) -> None:
    candidate_path = tmp_path / "candidate.jsonl"
    destination = tmp_path / "training.jsonl"
    manifest_path = tmp_path / "promotion.json"
    source_content = json.dumps(_candidate()) + "\n"
    candidate_path.write_text(source_content, encoding="utf-8")

    promote_reviewed_candidates(candidate_path, destination, audit_destination=manifest_path)

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["schema_version"] == "cityagent.policy-training-promotion.v1"
    assert (
        manifest["source_candidate_sha256"]
        == hashlib.sha256(candidate_path.read_bytes()).hexdigest()
    )
    assert manifest["promoted"] == [
        {
            "id": "review-candidate-001",
            "reviewer": "test reviewer",
            "reviewed_at": "2026-09-19",
            "source_group": "candidate-source-v1",
            "split": "train",
        }
    ]
    assert "expected" not in manifest
    assert "input" not in manifest


def test_existing_audit_destination_rejects_without_creating_training_output(
    tmp_path: Path,
) -> None:
    candidate_path = tmp_path / "candidate.jsonl"
    destination = tmp_path / "training.jsonl"
    manifest_path = tmp_path / "promotion.json"
    candidate_path.write_text(json.dumps(_candidate()) + "\n", encoding="utf-8")
    manifest_path.write_text("existing audit", encoding="utf-8")

    with pytest.raises(FileExistsError, match="audit destination already exists"):
        promote_reviewed_candidates(candidate_path, destination, audit_destination=manifest_path)

    assert not destination.exists()
    assert manifest_path.read_text(encoding="utf-8") == "existing audit"


def _candidate() -> dict[str, object]:
    return {
        "schema_version": "cityagent.policy-training-candidate.v1",
        "id": "review-candidate-001",
        "split": "train",
        "source_group": "candidate-source-v1",
        "question_family": "review-flow",
        "input": {
            "question": "审核流程测试问题",
            "city": "上海市",
            "tool_schema_version": "cityagent.policy-tool.v1",
            "allowed_tools": ["policy_search"],
        },
        "expected": {"action": "clarify", "claims": []},
        "source_snapshot": [
            {
                "evidence_id": "candidate-evidence-001",
                "document_id": "candidate-document-001",
                "file_hash": "a" * 64,
            }
        ],
        "provenance": {
            "source_file_hash": "a" * 64,
            "official_source_url": "https://example.test/policy",
            "reviewed_at": "2026-09-19",
        },
        "review": {
            "decision": "approved",
            "reviewer": "test reviewer",
            "reviewed_at": "2026-09-19",
        },
    }
