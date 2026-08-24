"""Tests for conservative MySQL keyword retrieval behavior."""

from __future__ import annotations

import unittest
from datetime import date

from urban_renewal_agent.application.mysql_keyword_retrieval import (
    MysqlKeywordRetrievalService,
    analyze_query,
    city_scopes,
)
from urban_renewal_agent.domain.keyword_retrieval_models import (
    EvidenceCard,
    KeywordSearchCriteria,
    KeywordSearchRequest,
)


class MysqlKeywordRetrievalTests(unittest.TestCase):
    """Keep exact policy evidence conservative before semantic retrieval is added."""

    def test_analyze_query_extracts_standard_number_and_article(self) -> None:
        query = analyze_query("GB 50180-2018 第十条")

        self.assertEqual(query.document_reference, "GB50180-2018")
        self.assertEqual(query.article_label, "第十条")
        self.assertIsNone(query.text_hint)

    def test_city_scope_includes_national_sources_for_shanghai(self) -> None:
        self.assertEqual(city_scopes("上海市"), ("上海市", "全国"))

    def test_article_without_document_clue_requests_clarification(self) -> None:
        repository = _FakeRepository([_evidence("城乡规划法"), _evidence("土地管理法")])
        result = MysqlKeywordRetrievalService(repository).search(KeywordSearchRequest(query="第十条"))

        self.assertTrue(result.clarification_needed)
        self.assertIn("请补充文件名", result.message)
        self.assertEqual(repository.criteria.article_label, "第十条")
        self.assertIsNone(repository.criteria.document_reference)

    def test_document_clue_and_article_do_not_request_clarification(self) -> None:
        repository = _FakeRepository([_evidence("中华人民共和国城乡规划法")])
        result = MysqlKeywordRetrievalService(repository).search(
            KeywordSearchRequest(query="中华人民共和国城乡规划法第十条")
        )

        self.assertFalse(result.clarification_needed)
        self.assertEqual(repository.criteria.article_label, "第十条")
        self.assertEqual(repository.criteria.text_hint, "中华人民共和国城乡规划法")

    def test_no_match_returns_cannot_confirm_message(self) -> None:
        result = MysqlKeywordRetrievalService(_FakeRepository([])).search(
            KeywordSearchRequest(query="不存在的规划文件")
        )

        self.assertFalse(result.clarification_needed)
        self.assertEqual(result.matches, ())
        self.assertIn("无法确认", result.message)


class _FakeRepository:
    """Capture application criteria without opening a real database connection."""

    def __init__(self, matches: list[EvidenceCard]) -> None:
        self._matches = matches
        self.criteria: KeywordSearchCriteria | None = None

    def search(self, criteria: KeywordSearchCriteria) -> list[EvidenceCard]:
        self.criteria = criteria
        return self._matches


def _evidence(title: str) -> EvidenceCard:
    """Create a minimal source card used to test ambiguity behavior."""

    return EvidenceCard(
        chunk_id=f"chunk-{title}",
        content="第十条 测试原文。",
        char_start=0,
        char_end=8,
        heading="第一章",
        page_number=None,
        clause_label="第十条",
        title=title,
        document_number=None,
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


if __name__ == "__main__":
    unittest.main()
