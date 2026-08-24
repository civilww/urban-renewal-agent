"""Create a semantic query vector and pass it to the source-linked vector store."""

from __future__ import annotations

from typing import Protocol

from urban_renewal_agent.application.vector_indexing import TextEmbedder
from urban_renewal_agent.domain.vector_models import (
    SemanticSearchRequest,
    VectorHit,
    VectorSearchCriteria,
)


class SemanticVectorRepository(Protocol):
    """The read capability required for semantic candidate recall."""

    def search(self, criteria: VectorSearchCriteria) -> list[VectorHit]:
        """Return nearest source keys and scores for one already-embedded query."""


class SemanticRetrievalService:
    """Convert a user question into a constrained vector recall operation."""

    def __init__(self, embedder: TextEmbedder, repository: SemanticVectorRepository) -> None:
        self._embedder = embedder
        self._repository = repository

    def search(self, request: SemanticSearchRequest) -> list[VectorHit]:
        """Embed one question and recall only the city plus national policy scope."""

        embeddings = self._embedder.embed_texts([request.query])
        if len(embeddings) != 1:
            raise ValueError("semantic search must receive exactly one query embedding")
        criteria = VectorSearchCriteria(
            query_embedding=tuple(float(value) for value in embeddings[0]),
            cities=semantic_city_scopes(request.city),
            limit=request.limit,
        )
        return self._repository.search(criteria)


def semantic_city_scopes(city: str) -> tuple[str, ...]:
    """Include national policy when a project asks about one particular city."""

    normalized = city.strip()
    return ("全国",) if normalized == "全国" else (normalized, "全国")
