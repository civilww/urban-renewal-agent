from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest

from urban_renewal_agent.application.policy_training_data import load_policy_training_examples


def test_f0_examples_are_reviewed_and_split_isolated() -> None:
    project_root = Path(__file__).resolve().parents[2]
    examples = load_policy_training_examples(
        project_root / "data" / "training" / "policy_training_examples.jsonl"
    )

    assert {example.split for example in examples} == {"train", "development", "test"}
    assert {str(example.expected["action"]) for example in examples} == {
        "query",
        "clarify",
        "refuse",
        "report_tool_failure",
    }
    assert all(example.review_status == "approved" for example in examples)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"review_status": "draft"}, "must be approved"),
        ({"split": "test"}, "crosses dataset splits"),
    ],
)
def test_rejects_unreviewed_or_cross_split_examples(change: dict[str, str], message: str) -> None:
    first = _row("first")
    second = _row("second")
    second.update(change)
    if "source_group" not in change:
        second["source_group"] = first["source_group"]
        second["split"] = "test"
    with pytest.raises(ValueError, match=message):
        _load_rows(first, second)


def test_rejects_hidden_reasoning_and_unknown_citation() -> None:
    hidden = _row("hidden")
    hidden["expected"]["reasoning"] = "private trace"
    with pytest.raises(ValueError, match="hidden reasoning"):
        _load_rows(hidden)

    citation = _row("citation")
    citation["expected"]["claims"] = [{"text": "已核验。", "citation_ids": ["unknown"]}]
    with pytest.raises(ValueError, match="outside source_snapshot"):
        _load_rows(citation)

    bad_hash = _row("bad-hash")
    bad_hash["source_snapshot"][0]["file_hash"] = "not-a-sha256"
    with pytest.raises(ValueError, match="source_snapshot file_hash"):
        _load_rows(bad_hash)


def _load_rows(*rows: dict[str, object]) -> None:
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "examples.jsonl"
        path.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
        load_policy_training_examples(path)


def _row(identifier: str) -> dict[str, object]:
    return {
        "schema_version": "cityagent.policy-training-example.v1",
        "id": identifier,
        "split": "train",
        "source_group": f"{identifier}-source",
        "question_family": "test",
        "review_status": "approved",
        "input": {
            "question": "测试问题",
            "city": "上海市",
            "tool_schema_version": "cityagent.policy-tool.v1",
            "allowed_tools": ["policy_search"],
        },
        "expected": {"action": "query", "claims": []},
        "source_snapshot": [
            {
                "evidence_id": "source-001",
                "document_id": "document-001",
                "file_hash": "a" * 64,
            }
        ],
        "provenance": {
            "source_file_hash": "a" * 64,
            "official_source_url": "https://example.com/source",
            "reviewed_at": "2026-09-19",
        },
    }
