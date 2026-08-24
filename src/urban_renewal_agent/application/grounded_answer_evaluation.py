"""Evaluate grounded-answer behavior using observable evidence and refusal conditions."""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from pathlib import Path
from typing import Protocol

from urban_renewal_agent.domain.evaluation_models import (
    GroundedAnswerEvaluationCase,
    GroundedAnswerEvaluationResult,
    GroundedAnswerEvaluationSummary,
)
from urban_renewal_agent.domain.grounded_answer_models import GroundedAnswer, GroundedAnswerRequest

_CITATION_PATTERN = re.compile(r"(?:〔|\[)[0-9a-fA-F-]{36}(?:〕|\])")


class GroundedAnswerUseCase(Protocol):
    """The answer capability required to run a repeatable evaluation case."""

    def answer(self, request: GroundedAnswerRequest) -> GroundedAnswer:
        """Return a safe answer state for one public evaluation question."""


def load_evaluation_cases(path: Path) -> tuple[GroundedAnswerEvaluationCase, ...]:
    """Load JSONL cases and reject malformed or duplicate identifiers before an eval run."""

    cases: list[GroundedAnswerEvaluationCase] = []
    known_ids: set[str] = set()
    for line_number, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not raw_line.strip():
            continue
        try:
            row = json.loads(raw_line)
        except json.JSONDecodeError as error:
            raise ValueError(f"invalid JSONL at line {line_number}") from error
        case = GroundedAnswerEvaluationCase(
            id=str(row["id"]),
            query=str(row["query"]),
            city=str(row["city"]),
            expected_status=str(row["expected_status"]),
            required_title_fragments=tuple(str(value) for value in row.get("required_title_fragments", [])),
            note=str(row["note"]),
        )
        if case.id in known_ids:
            raise ValueError(f"duplicate evaluation case id: {case.id}")
        known_ids.add(case.id)
        cases.append(case)
    if not cases:
        raise ValueError("evaluation case file must contain at least one case")
    return tuple(cases)


def evaluate_case(
    case: GroundedAnswerEvaluationCase,
    actual_answer: GroundedAnswer,
) -> GroundedAnswerEvaluationResult:
    """Judge one answer's status, citation presence, and expected source-title signals."""

    reasons: list[str] = []
    if actual_answer.status != case.expected_status:
        reasons.append(f"expected status {case.expected_status}, got {actual_answer.status}")
    if case.expected_status == "grounded":
        if not actual_answer.answer.strip():
            reasons.append("grounded answer was empty")
        if not actual_answer.citations:
            reasons.append("grounded answer had no evidence cards")
        if not _CITATION_PATTERN.search(actual_answer.answer):
            reasons.append("grounded answer had no chunk_id citation")
    elif case.expected_status == "clarification_needed":
        if "补充" not in actual_answer.answer:
            reasons.append("clarification response did not ask for more document clues")
    elif case.expected_status == "insufficient_evidence":
        if "无法确认" not in actual_answer.answer:
            reasons.append("insufficient-evidence response did not say cannot confirm")
        if actual_answer.citations:
            reasons.append("insufficient-evidence response unexpectedly included evidence cards")
    titles = [citation.title for citation in actual_answer.citations]
    for fragment in case.required_title_fragments:
        if not any(fragment in title for title in titles):
            reasons.append(f"no citation title contained required fragment: {fragment}")
    return GroundedAnswerEvaluationResult(
        case_id=case.id,
        passed=not reasons,
        actual_status=actual_answer.status,
        reasons=tuple(reasons),
    )


def evaluate_cases(
    cases: Iterable[GroundedAnswerEvaluationCase],
    answer_service: GroundedAnswerUseCase,
) -> GroundedAnswerEvaluationSummary:
    """Run every public case once and return a compact, reproducible result summary."""

    results = tuple(
        evaluate_case(
            case,
            answer_service.answer(GroundedAnswerRequest(query=case.query, city=case.city)),
        )
        for case in cases
    )
    return GroundedAnswerEvaluationSummary(results=results)
