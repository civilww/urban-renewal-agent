"""Run or preview the public grounded-answer evaluation set."""

from __future__ import annotations

import argparse
import json
from collections.abc import Iterable
from pathlib import Path

from urban_renewal_agent.application.grounded_answer import GroundedAnswerService
from urban_renewal_agent.application.grounded_answer_evaluation import (
    GroundedAnswerUseCase,
    evaluate_case,
    load_evaluation_cases,
)
from urban_renewal_agent.application.hybrid_retrieval import HybridRetrievalService
from urban_renewal_agent.application.mysql_keyword_retrieval import MysqlKeywordRetrievalService
from urban_renewal_agent.application.semantic_retrieval import SemanticRetrievalService
from urban_renewal_agent.config import AppSettings
from urban_renewal_agent.domain.evaluation_models import (
    GroundedAnswerEvaluationCase,
    GroundedAnswerEvaluationResult,
    GroundedAnswerEvaluationSummary,
)
from urban_renewal_agent.domain.grounded_answer_models import GroundedAnswerRequest
from urban_renewal_agent.infrastructure.embeddings import BgeSmallZhEmbedder
from urban_renewal_agent.infrastructure.milvus_repository import MilvusVectorRepository
from urban_renewal_agent.infrastructure.mysql_keyword_repository import MysqlKeywordRepository
from urban_renewal_agent.infrastructure.openai_compatible_generator import (
    OpenAICompatibleAnswerGenerator,
    OpenAICompatibleSettings,
)

_DEFAULT_CASES = Path("evals/grounded_answer_cases.jsonl")


def save_evaluation_summary(
    summary: GroundedAnswerEvaluationSummary,
    output_path: Path,
    *,
    run_state: str = "completed",
) -> Path:
    """Persist credential-free results with an explicit state for interrupted-run diagnosis."""

    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"run_state": run_state, **summary.to_dict()}
    output_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return output_path


def run_cases_with_progress(
    cases: Iterable[GroundedAnswerEvaluationCase],
    answer_service: GroundedAnswerUseCase,
    output_path: Path | None,
) -> GroundedAnswerEvaluationSummary:
    """Evaluate one case at a time, emitting progress and persisting every completed result."""

    case_list = tuple(cases)
    results: list[GroundedAnswerEvaluationResult] = []
    if output_path:
        save_evaluation_summary(GroundedAnswerEvaluationSummary(results=()), output_path, run_state="running")
    for index, case in enumerate(case_list, start=1):
        print(
            json.dumps(
                {"event": "case_started", "case_id": case.id, "index": index, "total": len(case_list)},
                ensure_ascii=False,
            ),
            flush=True,
        )
        answer = answer_service.answer(GroundedAnswerRequest(query=case.query, city=case.city))
        result = evaluate_case(case, answer)
        results.append(result)
        summary = GroundedAnswerEvaluationSummary(results=tuple(results))
        if output_path:
            save_evaluation_summary(summary, output_path, run_state="running")
        print(
            json.dumps(
                {"event": "case_completed", "case_id": case.id, "passed": result.passed},
                ensure_ascii=False,
            ),
            flush=True,
        )
    summary = GroundedAnswerEvaluationSummary(results=tuple(results))
    if output_path:
        save_evaluation_summary(summary, output_path, run_state="completed")
    return summary


def main() -> None:
    """Preview public cases by default; `--run` performs model calls and prints JSON results."""

    parser = argparse.ArgumentParser(description="Evaluate citation-grounded policy answers.")
    parser.add_argument("--cases", type=Path, default=_DEFAULT_CASES, help="Path to public JSONL cases.")
    execution_mode = parser.add_mutually_exclusive_group()
    execution_mode.add_argument("--run", action="store_true", help="Call the configured model once per case.")
    execution_mode.add_argument("--dry-run", action="store_true", help="Preview cases without model calls (default).")
    parser.add_argument("--output", type=Path, help="Save a real-run JSON summary to this path.")
    args = parser.parse_args()
    cases = load_evaluation_cases(args.cases)
    if args.dry_run or not args.run:
        print(json.dumps({"dry_run": True, "case_count": len(cases), "case_ids": [case.id for case in cases]}))
        return
    settings = AppSettings.from_environment()
    if not settings.mysql.user or not settings.mysql.password:
        raise SystemExit("MYSQL_USER and MYSQL_PASSWORD must be configured in local .env.")
    repository = MysqlKeywordRepository(settings.mysql)
    hybrid_service = HybridRetrievalService(
        MysqlKeywordRetrievalService(repository),
        SemanticRetrievalService(BgeSmallZhEmbedder(), MilvusVectorRepository(settings.milvus)),
        repository,
    )
    answer_service = GroundedAnswerService(
        hybrid_service,
        OpenAICompatibleAnswerGenerator(OpenAICompatibleSettings.from_environment()),
    )
    summary = run_cases_with_progress(cases, answer_service, args.output)
    payload = summary.to_dict()
    if args.output:
        payload["result_path"] = str(args.output)
    print(json.dumps(payload, ensure_ascii=False))


if __name__ == "__main__":
    main()
