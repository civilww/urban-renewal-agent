"""F0 loading and validation for reviewed, split-isolated policy training data."""

from __future__ import annotations

import json
import re
from pathlib import Path

from urban_renewal_agent.domain.policy_training_models import (
    PolicyTrainingExample,
    as_object,
    as_snapshot,
    as_string,
    as_string_list,
    reject_hidden_reasoning,
)

_SPLITS = {"train", "development", "test"}
_ACTIONS = {"query", "clarify", "refuse", "report_tool_failure"}
_FILE_HASH = re.compile(r"^[0-9a-f]{64}$")
_SCHEMA_VERSION = "cityagent.policy-training-example.v1"


def load_policy_training_examples(path: Path) -> tuple[PolicyTrainingExample, ...]:
    """Load F0 JSONL only when every row is reviewed and leakage-free."""

    examples: list[PolicyTrainingExample] = []
    known_ids: set[str] = set()
    group_splits: dict[str, str] = {}
    for line_number, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not raw_line.strip():
            continue
        try:
            raw = json.loads(raw_line)
        except json.JSONDecodeError as error:
            raise ValueError(f"invalid training JSONL at line {line_number}") from error
        example = _example_from_dict(raw)
        if example.id in known_ids:
            raise ValueError(f"duplicate training example id: {example.id}")
        known_ids.add(example.id)
        previous_split = group_splits.setdefault(example.source_group, example.split)
        if previous_split != example.split:
            raise ValueError(f"source_group crosses dataset splits: {example.source_group}")
        examples.append(example)
    if not examples:
        raise ValueError("training example file must contain at least one row")
    return tuple(examples)


def _example_from_dict(value: object) -> PolicyTrainingExample:
    raw = as_object(value, "training example")
    reject_hidden_reasoning(raw)
    if raw.get("schema_version") != _SCHEMA_VERSION:
        raise ValueError("unsupported training example schema_version")
    split = as_string(raw.get("split"), "split")
    if split not in _SPLITS:
        raise ValueError("split must be train, development, or test")
    review_status = as_string(raw.get("review_status"), "review_status")
    if review_status != "approved":
        raise ValueError("training example source must be approved")
    input_payload = as_object(raw.get("input"), "input")
    _validate_input(input_payload)
    expected = as_object(raw.get("expected"), "expected")
    snapshot = as_snapshot(raw.get("source_snapshot"))
    if any(not _FILE_HASH.fullmatch(row["file_hash"]) for row in snapshot):
        raise ValueError("source_snapshot file_hash must be a lowercase SHA-256")
    _validate_expected(expected, {row["evidence_id"] for row in snapshot})
    provenance = as_object(raw.get("provenance"), "provenance")
    _validate_provenance(provenance)
    return PolicyTrainingExample(
        id=as_string(raw.get("id"), "id"),
        split=split,
        source_group=as_string(raw.get("source_group"), "source_group"),
        question_family=as_string(raw.get("question_family"), "question_family"),
        review_status=review_status,
        input=input_payload,
        expected=expected,
        source_snapshot=snapshot,
        provenance={key: as_string(item, f"provenance.{key}") for key, item in provenance.items()},
    )


def _validate_input(value: dict[str, object]) -> None:
    as_string(value.get("question"), "input.question")
    as_string(value.get("city"), "input.city")
    if value.get("tool_schema_version") != "cityagent.policy-tool.v1":
        raise ValueError("input.tool_schema_version is unsupported")
    allowed_tools = as_string_list(value.get("allowed_tools"), "input.allowed_tools")
    if set(allowed_tools) - {"policy_search"}:
        raise ValueError("input.allowed_tools contains an unknown tool")


def _validate_expected(value: dict[str, object], allowed_evidence_ids: set[str]) -> None:
    action = as_string(value.get("action"), "expected.action")
    if action not in _ACTIONS:
        raise ValueError("expected.action is unsupported")
    raw_claims = value.get("claims", [])
    if not isinstance(raw_claims, list):
        raise TypeError("expected.claims must be a list")
    for index, raw_claim in enumerate(raw_claims, start=1):
        claim = as_object(raw_claim, f"expected.claims[{index}]")
        as_string(claim.get("text"), f"expected.claims[{index}].text")
        citation_ids = as_string_list(
            claim.get("citation_ids"), f"expected.claims[{index}].citation_ids"
        )
        unknown = set(citation_ids) - allowed_evidence_ids
        if unknown:
            raise ValueError("expected claim references evidence outside source_snapshot")


def _validate_provenance(value: dict[str, object]) -> None:
    if set(value) != {"source_file_hash", "official_source_url", "reviewed_at"}:
        raise ValueError(
            "provenance must contain only source_file_hash, official_source_url, reviewed_at"
        )
    source_hash = as_string(value["source_file_hash"], "provenance.source_file_hash")
    if not _FILE_HASH.fullmatch(source_hash):
        raise ValueError("provenance.source_file_hash must be a lowercase SHA-256")
    as_string(value["official_source_url"], "provenance.official_source_url")
    as_string(value["reviewed_at"], "provenance.reviewed_at")
