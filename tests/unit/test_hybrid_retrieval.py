"""Tests for conservative RRF fusion of MySQL evidence and semantic candidates."""

from __future__ import annotations

import unittest
from datetime import date

from urban_renewal_agent.application.hybrid_retrieval import (
    HybridRetrievalService,
    reciprocal_rank_fusion,
)
from urban_renewal_agent.domain.hybrid_retrieval_models import HybridSearchRequest
from urban_renewal_agent.domain.keyword_retrieval_models import EvidenceCard, KeywordSearchResult
from urban_renewal_agent.domain.vector_models import VectorHit


class ReciprocalRankFusionTests(unittest.TestCase):
    """Prove shared, source-grounded candidates gain rank without comparing raw scores."""

    def test_shared_chunk_is_ranked_first_and_keeps_both_sources(self) -> None:
        fused = reciprocal_rank_fusion(("chunk-a", "chunk-b"), ("chunk-b", "chunk-c"))

        self.assertEqual(fused[0].chunk_id, "chunk-b")
        self.assertEqual(fused[0].matched_by, ("keyword", "semantic"))
        self.assertGreater(fused[0].rrf_score, fused[1].rrf_score)

    def test_duplicate_ids_do_not_gain_extra_rank_credit(self) -> None:
        fused = reciprocal_rank_fusion(("chunk-a", "chunk-a"), ("chunk-b",))

        self.assertEqual(len(fused), 2)
        self.assertEqual(next(item for item in fused if item.chunk_id == "chunk-a").keyword_rank, 1)


class HybridRetrievalServiceTests(unittest.TestCase):
    """Protect ambiguity, source lookup, and semantic-service fallback behavior."""

    def test_ambiguous_article_does_not_call_semantic_search(self) -> None:
        keyword = _FakeKeywordService(
            KeywordSearchResult(
                query="第十条",
                clarification_needed=True,
                message="请补充文件名。",
                matches=(_card("chunk-a"), _card("chunk-b")),
            )
        )
        semantic = _FakeSemanticService([])
        result = HybridRetrievalService(keyword, semantic, _FakeEvidenceLookup([])).search(
            HybridSearchRequest(query="第十条")
        )

        self.assertTrue(result.clarification_needed)
        self.assertEqual(result.retrieval_mode, "keyword_only")
        self.assertEqual(semantic.call_count, 0)

    def test_semantic_candidate_is_returned_only_after_mysql_card_lookup(self) -> None:
        keyword = _FakeKeywordService(_keyword_result("居住区服务设施", ()))
        semantic = _FakeSemanticService([_hit("chunk-c")])
        lookup = _FakeEvidenceLookup([_card("chunk-c")])
        result = HybridRetrievalService(keyword, semantic, lookup).search(
            HybridSearchRequest(query="居住区公共服务设施如何配置", city="上海市")
        )

        self.assertEqual(result.retrieval_mode, "hybrid")
        self.assertEqual(result.matches[0].evidence.chunk_id, "chunk-c")
        self.assertEqual(result.matches[0].matched_by, ("semantic",))
        self.assertEqual(lookup.cities, ("上海市", "全国"))

    def test_low_score_semantic_only_candidates_are_not_policy_evidence(self) -> None:
        lookup = _FakeEvidenceLookup([_card("chunk-low")])
        result = HybridRetrievalService(
            _FakeKeywordService(_keyword_result("不存在的规范", ())),
            _FakeSemanticService([_hit("chunk-low", score=0.69)]),
            lookup,
        ).search(HybridSearchRequest(query="不存在的规范"))

        self.assertEqual(result.matches, ())
        self.assertEqual(lookup.chunk_ids, ())
        self.assertIn("相关度足够", result.message)

    def test_threshold_score_semantic_candidate_is_kept_after_mysql_lookup(self) -> None:
        result = HybridRetrievalService(
            _FakeKeywordService(_keyword_result("语义问题", ())),
            _FakeSemanticService([_hit("chunk-threshold", score=0.70)]),
            _FakeEvidenceLookup([_card("chunk-threshold")]),
        ).search(HybridSearchRequest(query="语义问题"))

        self.assertEqual(result.matches[0].evidence.chunk_id, "chunk-threshold")

    def test_exact_keyword_evidence_survives_low_score_semantic_noise(self) -> None:
        result = HybridRetrievalService(
            _FakeKeywordService(_keyword_result("GB 50180-2018", (_card("chunk-exact"),))),
            _FakeSemanticService([_hit("chunk-noise", score=0.55)]),
            _FakeEvidenceLookup([]),
        ).search(HybridSearchRequest(query="GB 50180-2018"))

        self.assertEqual([match.evidence.chunk_id for match in result.matches], ["chunk-exact"])

    def test_shared_keyword_and_semantic_card_is_rrf_ranked_first(self) -> None:
        keyword = _FakeKeywordService(
            _keyword_result("GB 50180-2018", (_card("chunk-a"), _card("chunk-b")))
        )
        semantic = _FakeSemanticService([_hit("chunk-b"), _hit("chunk-c")])
        lookup = _FakeEvidenceLookup([_card("chunk-b"), _card("chunk-c")])
        result = HybridRetrievalService(keyword, semantic, lookup).search(
            HybridSearchRequest(query="GB 50180-2018", limit=3)
        )

        self.assertEqual(result.matches[0].evidence.chunk_id, "chunk-b")
        self.assertEqual(result.matches[0].matched_by, ("keyword", "semantic"))

    def test_semantic_failure_falls_back_to_keyword_evidence(self) -> None:
        keyword = _FakeKeywordService(_keyword_result("GB 50180-2018", (_card("chunk-a"),)))
        semantic = _FakeSemanticService([], error=RuntimeError("Milvus unavailable"))
        result = HybridRetrievalService(keyword, semantic, _FakeEvidenceLookup([])).search(
            HybridSearchRequest(query="GB 50180-2018")
        )

        self.assertEqual(result.retrieval_mode, "keyword_only")
        self.assertEqual(result.matches[0].evidence.chunk_id, "chunk-a")
        self.assertIn("降级", result.message)

    def test_no_source_backed_candidates_returns_cannot_confirm(self) -> None:
        result = HybridRetrievalService(
            _FakeKeywordService(_keyword_result("不存在", ())),
            _FakeSemanticService([]),
            _FakeEvidenceLookup([]),
        ).search(HybridSearchRequest(query="不存在"))

        self.assertEqual(result.matches, ())
        self.assertIn("无法确认", result.message)


class _FakeKeywordService:
    """Return one predetermined keyword result without MySQL access."""

    def __init__(self, result: KeywordSearchResult) -> None:
        self._result = result

    def search(self, request: object) -> KeywordSearchResult:
        return self._result


class _FakeSemanticService:
    """Return vector IDs or raise a controlled infrastructure failure."""

    def __init__(self, hits: list[VectorHit], *, error: RuntimeError | None = None) -> None:
        self._hits = hits
        self._error = error
        self.call_count = 0

    def search(self, request: object) -> list[VectorHit]:
        self.call_count += 1
        if self._error is not None:
            raise self._error
        return self._hits


class _FakeEvidenceLookup:
    """Return citation-complete MySQL cards for supplied semantic chunk IDs."""

    def __init__(self, cards: list[EvidenceCard]) -> None:
        self._cards = cards
        self.chunk_ids: tuple[str, ...] | None = None
        self.cities: tuple[str, ...] | None = None

    def find_by_chunk_ids(
        self, chunk_ids: tuple[str, ...], cities: tuple[str, ...]
    ) -> list[EvidenceCard]:
        self.chunk_ids = chunk_ids
        self.cities = cities
        return self._cards


def _keyword_result(query: str, cards: tuple[EvidenceCard, ...]) -> KeywordSearchResult:
    """Create a normal exact-retrieval response for hybrid behavior tests."""

    return KeywordSearchResult(
        query=query,
        clarification_needed=False,
        message="keyword result",
        matches=cards,
    )


def _hit(chunk_id: str, *, score: float = 0.9) -> VectorHit:
    """Create one minimal source-linked semantic hit with a controlled COSINE score."""

    return VectorHit(
        chunk_id=chunk_id,
        score=score,
        document_id="document-001",
        document_version_id="version-001",
        city="全国",
        document_type="standard",
        document_status="active",
    )


def _card(chunk_id: str) -> EvidenceCard:
    """Create one citation-complete card without opening MySQL."""

    return EvidenceCard(
        chunk_id=chunk_id,
        content="测试政策原文。",
        char_start=0,
        char_end=6,
        heading="第一章",
        page_number=None,
        clause_label="第十条",
        title="测试规划文件",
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


if __name__ == "__main__":
    unittest.main()
