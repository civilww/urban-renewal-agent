"""Data contracts for source-grounded MySQL and Milvus hybrid retrieval."""

from __future__ import annotations

from dataclasses import dataclass

from urban_renewal_agent.domain.keyword_retrieval_models import EvidenceCard


@dataclass(frozen=True)
class HybridSearchRequest:
    """One user query that can use exact and semantic policy retrieval together."""

    query: str
    city: str = "上海市"
    limit: int = 5

    def __post_init__(self) -> None:
        if not self.query.strip():
            raise ValueError("query must not be empty")
        if not self.city.strip():
            raise ValueError("city must not be empty")
        if not 1 <= self.limit <= 10:
            raise ValueError("limit must be between 1 and 10")


@dataclass(frozen=True)
class FusedChunk:
    """One stable chunk ID with its source ranks and reciprocal-rank score."""

    chunk_id: str
    rrf_score: float
    keyword_rank: int | None
    semantic_rank: int | None

    @property
    def matched_by(self) -> tuple[str, ...]:
        """Name every retrieval channel that independently recalled this source."""

        sources: list[str] = []
        if self.keyword_rank is not None:
            sources.append("keyword")
        if self.semantic_rank is not None:
            sources.append("semantic")
        return tuple(sources)


@dataclass(frozen=True)
class HybridEvidence:
    """A MySQL evidence card plus transparent information about why it ranked."""

    evidence: EvidenceCard
    rrf_score: float
    matched_by: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        """Return JSON-ready source evidence without losing RRF audit information."""

        return {
            "evidence": self.evidence.to_dict(),
            "rrf_score": round(self.rrf_score, 8),
            "matched_by": list(self.matched_by),
        }


@dataclass(frozen=True)
class HybridSearchResult:
    """The complete hybrid response, including ambiguity and degradation signals."""

    query: str
    clarification_needed: bool
    retrieval_mode: str
    message: str
    matches: tuple[HybridEvidence, ...]

    def to_dict(self) -> dict[str, object]:
        """Return the public response shape while preserving citation-card boundaries."""

        return {
            "query": self.query,
            "clarification_needed": self.clarification_needed,
            "retrieval_mode": self.retrieval_mode,
            "message": self.message,
            "matches": [match.to_dict() for match in self.matches],
        }
