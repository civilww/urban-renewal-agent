"""Pure retrieval rules; external stores are injected by later use cases."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence

from urban_renewal_agent.domain.models import (
    FusedCandidate,
    QueryKind,
    RankedCandidate,
    RetrievalMode,
)


def select_retrieval_mode(*, query_kind: QueryKind, vector_index_available: bool) -> RetrievalMode:
    """Choose a transparent retrieval path.

    Fundamental questions always start from MySQL knowledge cards. Document questions use
    hybrid retrieval only when the Milvus collection contains indexed chunks.
    """

    if query_kind is QueryKind.FUNDAMENTAL:
        return RetrievalMode.KNOWLEDGE_CARD
    if not vector_index_available:
        return RetrievalMode.KEYWORD_ONLY
    return RetrievalMode.HYBRID


def reciprocal_rank_fusion(
    ranked_lists: Sequence[Sequence[RankedCandidate]], *, constant: int = 60
) -> list[FusedCandidate]:
    """Fuse independent ranked lists without assuming comparable source scores."""

    if constant < 1:
        raise ValueError("constant must be positive")

    scores: defaultdict[str, float] = defaultdict(float)
    sources: defaultdict[str, set[str]] = defaultdict(set)
    for ranked_list in ranked_lists:
        for candidate in ranked_list:
            if candidate.rank < 1:
                raise ValueError("candidate rank must start at 1")
            scores[candidate.identifier] += 1 / (constant + candidate.rank)
            sources[candidate.identifier].add(candidate.source)

    fused = [
        FusedCandidate(identifier=identifier, score=score, sources=tuple(sorted(sources[identifier])))
        for identifier, score in scores.items()
    ]
    return sorted(fused, key=lambda item: (-item.score, item.identifier))
