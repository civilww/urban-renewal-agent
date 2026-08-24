"""Data contracts for repeatable public grounded-answer evaluation cases and results."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GroundedAnswerEvaluationCase:
    """One public question with observable outcome requirements, not a fabricated prose answer."""

    id: str
    query: str
    city: str
    expected_status: str
    required_title_fragments: tuple[str, ...]
    note: str

    def __post_init__(self) -> None:
        if not all(value.strip() for value in (self.id, self.query, self.city, self.expected_status, self.note)):
            raise ValueError("evaluation case text fields must not be empty")
        if self.expected_status not in {"grounded", "clarification_needed", "insufficient_evidence"}:
            raise ValueError("unsupported expected_status")


@dataclass(frozen=True)
class GroundedAnswerEvaluationResult:
    """One deterministic pass/fail judgment and its human-readable reasons."""

    case_id: str
    passed: bool
    actual_status: str
    reasons: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-ready result without retaining any provider credentials."""

        return {
            "case_id": self.case_id,
            "passed": self.passed,
            "actual_status": self.actual_status,
            "reasons": list(self.reasons),
        }


@dataclass(frozen=True)
class GroundedAnswerEvaluationSummary:
    """A small, display-ready aggregate for one evaluation run."""

    results: tuple[GroundedAnswerEvaluationResult, ...]

    @property
    def passed_count(self) -> int:
        """Count cases that satisfied every observable rule."""

        return sum(result.passed for result in self.results)

    @property
    def total_count(self) -> int:
        """Return the number of cases that were evaluated."""

        return len(self.results)

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-ready aggregate for an eval record or UI."""

        return {
            "passed_count": self.passed_count,
            "total_count": self.total_count,
            "results": [result.to_dict() for result in self.results],
        }
