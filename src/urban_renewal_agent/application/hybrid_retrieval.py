"""Fuse precise policy lookup with semantic recall without losing MySQL citation evidence."""

from __future__ import annotations

from typing import Protocol

from urban_renewal_agent.domain.hybrid_retrieval_models import (
    FusedChunk,
    HybridEvidence,
    HybridSearchRequest,
    HybridSearchResult,
)
from urban_renewal_agent.domain.keyword_retrieval_models import (
    EvidenceCard,
    KeywordSearchRequest,
    KeywordSearchResult,
)
from urban_renewal_agent.domain.vector_models import SemanticSearchRequest, VectorHit

RRF_K = 60
MIN_SEMANTIC_EVIDENCE_SCORE = 0.70
_CANDIDATE_LIMIT = 10


class KeywordRetrievalService(Protocol):
    """The precise policy-evidence lookup capability needed by hybrid retrieval."""

    def search(self, request: KeywordSearchRequest) -> KeywordSearchResult:
        """Return exact evidence cards or a conservative ambiguity signal."""


class SemanticRetrievalService(Protocol):
    """The semantic candidate-recall capability needed by hybrid retrieval."""

    def search(self, request: SemanticSearchRequest) -> list[VectorHit]:
        """Return source-linked vector hits and their COSINE scores for one question."""


class EvidenceLookupRepository(Protocol):
    """The MySQL source-card lookup capability required after vector recall."""

    def find_by_chunk_ids(self, chunk_ids: tuple[str, ...], cities: tuple[str, ...]) -> list[EvidenceCard]:
        """Return active source cards for the requested chunk IDs and scopes."""


class HybridRetrievalService:
    """Coordinate exact and thresholded semantic recall, then fuse only MySQL-backed evidence."""

    def __init__(
        self,
        keyword_service: KeywordRetrievalService,
        semantic_service: SemanticRetrievalService,
        evidence_repository: EvidenceLookupRepository,
    ) -> None:
        self._keyword_service = keyword_service
        self._semantic_service = semantic_service
        self._evidence_repository = evidence_repository

    def search(self, request: HybridSearchRequest) -> HybridSearchResult:
        """Return RRF-ranked source cards while rejecting weak semantic-only near-neighbors."""

        keyword_result = self._keyword_service.search(
            KeywordSearchRequest(query=request.query, city=request.city, limit=_CANDIDATE_LIMIT)
        )
        if keyword_result.clarification_needed:
            return _clarification_result(keyword_result, request.limit)

        keyword_cards = keyword_result.matches
        try:
            raw_semantic_hits = self._semantic_service.search(
                SemanticSearchRequest(query=request.query, city=request.city, limit=_CANDIDATE_LIMIT)
            )
        except RuntimeError:
            return _keyword_only_result(keyword_result, request.limit)

        semantic_hits = tuple(
            hit for hit in raw_semantic_hits if hit.score >= MIN_SEMANTIC_EVIDENCE_SCORE
        )
        semantic_ids = tuple(hit.chunk_id for hit in semantic_hits)
        semantic_cards = self._evidence_repository.find_by_chunk_ids(
            semantic_ids,
            _city_scopes(request.city),
        )
        cards_by_id = {card.chunk_id: card for card in keyword_cards}
        cards_by_id.update({card.chunk_id: card for card in semantic_cards})
        fused = reciprocal_rank_fusion(
            tuple(card.chunk_id for card in keyword_cards),
            semantic_ids,
        )
        matches = tuple(
            HybridEvidence(
                evidence=cards_by_id[item.chunk_id],
                rrf_score=item.rrf_score,
                matched_by=item.matched_by,
            )
            for item in fused
            if item.chunk_id in cards_by_id
        )[: request.limit]
        if not matches:
            return HybridSearchResult(
                query=request.query,
                clarification_needed=False,
                retrieval_mode="hybrid",
                message="无法确认：未检索到可由 MySQL 核验且语义相关度足够的有效政策依据。请补充文件名、文号、标准号或原文关键词。",
                matches=(),
            )
        return HybridSearchResult(
            query=request.query,
            clarification_needed=False,
            retrieval_mode="hybrid",
            message=(
                f"已融合 {len(keyword_cards)} 条精确候选和 {len(semantic_cards)} 条达标语义候选。"
                "以下内容均已由 MySQL 原文回查，不构成审批或法律结论。"
            ),
            matches=matches,
        )


def reciprocal_rank_fusion(
    keyword_chunk_ids: tuple[str, ...],
    semantic_chunk_ids: tuple[str, ...],
    *,
    k: int = RRF_K,
) -> tuple[FusedChunk, ...]:
    """Fuse two ranked ID lists using RRF while preserving each source rank for audit."""

    if k < 1:
        raise ValueError("RRF k must be at least 1")
    keyword_ranks = _first_ranks(keyword_chunk_ids)
    semantic_ranks = _first_ranks(semantic_chunk_ids)
    chunk_ids = keyword_ranks.keys() | semantic_ranks.keys()
    fused = [
        FusedChunk(
            chunk_id=chunk_id,
            rrf_score=_rrf_score(keyword_ranks.get(chunk_id), semantic_ranks.get(chunk_id), k),
            keyword_rank=keyword_ranks.get(chunk_id),
            semantic_rank=semantic_ranks.get(chunk_id),
        )
        for chunk_id in chunk_ids
    ]
    return tuple(
        sorted(
            fused,
            key=lambda item: (
                -item.rrf_score,
                item.keyword_rank if item.keyword_rank is not None else float("inf"),
                item.semantic_rank if item.semantic_rank is not None else float("inf"),
                item.chunk_id,
            ),
        )
    )


def _first_ranks(chunk_ids: tuple[str, ...]) -> dict[str, int]:
    """Keep only the first occurrence of an ID because duplicate recall adds no evidence."""

    ranks: dict[str, int] = {}
    for rank, chunk_id in enumerate(chunk_ids, start=1):
        ranks.setdefault(chunk_id, rank)
    return ranks


def _rrf_score(keyword_rank: int | None, semantic_rank: int | None, k: int) -> float:
    """Calculate one chunk's RRF sum from every source list where it appeared."""

    return sum(1 / (k + rank) for rank in (keyword_rank, semantic_rank) if rank is not None)


def _city_scopes(city: str) -> tuple[str, ...]:
    """Use the same city-plus-national policy boundary in evidence source lookup."""

    normalized = city.strip()
    return ("全国",) if normalized == "全国" else (normalized, "全国")


def _clarification_result(keyword_result: KeywordSearchResult, limit: int) -> HybridSearchResult:
    """Return MySQL ambiguity candidates without letting semantic search guess a document."""

    matches = tuple(
        HybridEvidence(evidence=card, rrf_score=0.0, matched_by=("keyword",))
        for card in keyword_result.matches[:limit]
    )
    return HybridSearchResult(
        query=keyword_result.query,
        clarification_needed=True,
        retrieval_mode="keyword_only",
        message=keyword_result.message,
        matches=matches,
    )


def _keyword_only_result(keyword_result: KeywordSearchResult, limit: int) -> HybridSearchResult:
    """Degrade safely when semantic infrastructure is unavailable without inventing evidence."""

    matches = tuple(
        HybridEvidence(evidence=card, rrf_score=0.0, matched_by=("keyword",))
        for card in keyword_result.matches[:limit]
    )
    if not matches:
        return HybridSearchResult(
            query=keyword_result.query,
            clarification_needed=False,
            retrieval_mode="keyword_only",
            message="无法确认：关键词检索未命中，且语义检索当前不可用。请补充文件名、文号、标准号或原文关键词。",
            matches=(),
        )
    return HybridSearchResult(
        query=keyword_result.query,
        clarification_needed=False,
        retrieval_mode="keyword_only",
        message="语义检索当前不可用，已降级为 MySQL 精确依据检索。以下内容仅为原文定位。",
        matches=matches,
    )
