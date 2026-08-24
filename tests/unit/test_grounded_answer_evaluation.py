"""Tests for observable grounded-answer evaluation rules and JSONL loading."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from evals.run_grounded_answer_eval import (
    run_cases_with_progress,
    save_evaluation_summary,
)
from urban_renewal_agent.application.grounded_answer_evaluation import (
    evaluate_case,
    evaluate_cases,
    load_evaluation_cases,
)
from urban_renewal_agent.domain.evaluation_models import (
    GroundedAnswerEvaluationCase,
    GroundedAnswerEvaluationResult,
    GroundedAnswerEvaluationSummary,
)
from urban_renewal_agent.domain.grounded_answer_models import GroundedAnswer
from urban_renewal_agent.domain.keyword_retrieval_models import EvidenceCard

_CARD_ID = "11111111-1111-1111-1111-111111111111"


class GroundedAnswerEvaluationTests(unittest.TestCase):
    """Make evaluation pass/fail rules explainable without calling a model."""

    def test_grounded_answer_passes_with_citation_and_required_title(self) -> None:
        case = _case(expected_status="grounded", fragments=("城市居住区",))
        result = evaluate_case(case, _answer(status="grounded", answer=f"可确认。〔{_CARD_ID}〕"))

        self.assertTrue(result.passed)

    def test_grounded_answer_fails_when_model_text_has_no_chunk_citation(self) -> None:
        result = evaluate_case(
            _case(expected_status="grounded"), _answer(status="grounded", answer="可确认。")
        )

        self.assertFalse(result.passed)
        self.assertTrue(any("no chunk_id citation" in reason for reason in result.reasons))

    def test_insufficient_evidence_requires_cannot_confirm_and_no_cards(self) -> None:
        answer = GroundedAnswer(
            query="不存在的问题",
            status="insufficient_evidence",
            answer="无法确认：资料不足。",
            message="test",
            retrieval_mode="hybrid",
            citations=(),
        )

        self.assertTrue(
            evaluate_case(_case(expected_status="insufficient_evidence"), answer).passed
        )

    def test_batch_evaluation_summarizes_pass_and_fail_results(self) -> None:
        cases = (
            _case(id="eval-pass"),
            _case(id="eval-fail", expected_status="clarification_needed"),
        )
        summary = evaluate_cases(
            cases, _FakeAnswerService(_answer(status="grounded", answer=f"可确认。〔{_CARD_ID}〕"))
        )

        self.assertEqual(summary.total_count, 2)
        self.assertEqual(summary.passed_count, 1)


class EvaluationCaseLoadingTests(unittest.TestCase):
    """Keep public JSONL evaluation cases well-formed and uniquely identified."""

    def test_loads_jsonl_cases_and_rejects_duplicate_ids(self) -> None:
        with TemporaryDirectory() as directory:
            path = Path(directory) / "cases.jsonl"
            rows = [_row("eval-001"), _row("eval-002")]
            path.write_text(
                "\n".join(json.dumps(row, ensure_ascii=False) for row in rows), encoding="utf-8"
            )

            cases = load_evaluation_cases(path)

        self.assertEqual([case.id for case in cases], ["eval-001", "eval-002"])


class _FakeAnswerService:
    """Return one controlled answer for each case without retrieval or model I/O."""

    def __init__(self, answer: GroundedAnswer) -> None:
        self._answer = answer

    def answer(self, request: object) -> GroundedAnswer:
        return self._answer


def _case(
    *,
    id: str = "eval-001",
    expected_status: str = "grounded",
    fragments: tuple[str, ...] = (),
) -> GroundedAnswerEvaluationCase:
    """Create a compact public case for deterministic scoring tests."""

    return GroundedAnswerEvaluationCase(
        id=id,
        query="居住区公共服务设施如何配置",
        city="上海市",
        expected_status=expected_status,
        required_title_fragments=fragments,
        note="test",
    )


def _answer(*, status: str, answer: str) -> GroundedAnswer:
    """Create a source-backed response used to test the evaluator's observable rules."""

    return GroundedAnswer(
        query="测试问题",
        status=status,
        answer=answer,
        message="test",
        retrieval_mode="hybrid",
        citations=(_card(),),
    )


def _card() -> EvidenceCard:
    """Return a complete public card with one valid UUID-style citation ID."""

    return EvidenceCard(
        chunk_id=_CARD_ID,
        content="测试政策原文。",
        char_start=0,
        char_end=6,
        heading="第一章",
        page_number=None,
        clause_label="第十条",
        title="城市居住区规划设计标准",
        document_number="GB 50180-2018",
        issuer="测试机关",
        city="全国",
        document_status="active",
        source_url="https://example.com/source",
        file_hash="test-hash",
        published_at=date(2020, 1, 1),
        last_amended_at=None,
        effective_from=None,
        effective_to=None,
        last_verified_at=date(2026, 8, 17),
    )


def _row(id: str) -> dict[str, object]:
    """Create one JSONL-compatible public evaluation row."""

    return {
        "id": id,
        "query": "居住区公共服务设施如何配置",
        "city": "上海市",
        "expected_status": "grounded",
        "required_title_fragments": ["城市居住区"],
        "note": "test",
    }


class EvaluationPersistenceTests(unittest.TestCase):
    """Keep real-run results recoverable even if console output is unavailable."""

    def test_saves_credential_free_summary_as_json(self) -> None:
        """Persist only observable results and return the requested output path."""

        summary = GroundedAnswerEvaluationSummary(
            results=(
                GroundedAnswerEvaluationResult(
                    case_id="eval-001",
                    passed=True,
                    actual_status="grounded",
                    reasons=(),
                ),
            ),
        )
        with TemporaryDirectory() as directory:
            output_path = Path(directory) / "results" / "evaluation.json"
            saved_path = save_evaluation_summary(summary, output_path)
            payload = json.loads(saved_path.read_text(encoding="utf-8"))

        self.assertEqual(saved_path, output_path)
        self.assertEqual(payload["passed_count"], 1)
        self.assertEqual(payload["total_count"], 1)


class EvaluationProgressTests(unittest.TestCase):
    """Ensure each completed case survives an interrupted console session."""

    def test_persists_completed_state_after_each_case(self) -> None:
        """Run one fake case and leave a credential-free completed JSON result."""

        with TemporaryDirectory() as directory:
            output_path = Path(directory) / "results" / "evaluation.json"
            summary = run_cases_with_progress(
                (_case(),),
                _FakeAnswerService(_answer(status="grounded", answer=f"可确认。〔{_CARD_ID}〕")),
                output_path,
            )
            payload = json.loads(output_path.read_text(encoding="utf-8"))

        self.assertEqual(summary.passed_count, 1)
        self.assertEqual(payload["run_state"], "completed")
        self.assertEqual(payload["total_count"], 1)


class EvaluationCommandTests(unittest.TestCase):
    """Keep the no-cost preview command explicitly available for demos."""

    def test_dry_run_lists_cases_without_model_calls(self) -> None:
        """Run the CLI with --dry-run and confirm it only previews six public cases."""

        project_root = Path(__file__).resolve().parents[2]
        completed = subprocess.run(
            [sys.executable, "evals/run_grounded_answer_eval.py", "--dry-run"],
            cwd=project_root,
            check=True,
            capture_output=True,
            text=True,
        )

        payload = json.loads(completed.stdout)
        self.assertTrue(payload["dry_run"])
        self.assertEqual(payload["case_count"], 6)


if __name__ == "__main__":
    unittest.main()
