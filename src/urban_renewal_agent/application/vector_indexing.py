"""Choose eligible chunks, embed them, then write vectors through a narrow port."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Protocol

from urban_renewal_agent.domain.vector_models import (
    ExcludedVectorChunk,
    VectorIndexPlan,
    VectorIndexResult,
    VectorRecord,
    VectorSourceChunk,
)


class TextEmbedder(Protocol):
    """The only embedding capability this use case needs."""

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Convert each input text into one same-sized semantic vector."""


class VectorIndexRepository(Protocol):
    """The only Milvus write capability this use case needs."""

    def ensure_collection(self) -> None:
        """Create the required collection if it does not exist."""

    def upsert(self, records: list[VectorRecord]) -> None:
        """Write source-linked vectors without storing the source text itself."""


def build_vector_index_plan(chunks: Iterable[VectorSourceChunk]) -> VectorIndexPlan:
    """Keep only approved, active policy-compliance chunks before any embedding work."""

    candidates: list[VectorSourceChunk] = []
    excluded: list[ExcludedVectorChunk] = []
    known_ids: set[str] = set()
    for chunk in chunks:
        if chunk.chunk_id in known_ids:
            raise ValueError(f"duplicate chunk_id in vector index input: {chunk.chunk_id}")
        known_ids.add(chunk.chunk_id)
        reason = _exclusion_reason(chunk)
        if reason is None:
            candidates.append(chunk)
        else:
            excluded.append(ExcludedVectorChunk(chunk_id=chunk.chunk_id, reason=reason))
    return VectorIndexPlan(candidates=tuple(candidates), excluded=tuple(excluded))


class VectorIndexingService:
    """Turn a reviewed source plan into records in the vector database."""

    def __init__(self, embedder: TextEmbedder, repository: VectorIndexRepository) -> None:
        self._embedder = embedder
        self._repository = repository

    def index_chunks(self, chunks: Iterable[VectorSourceChunk]) -> VectorIndexResult:
        """Embed approved chunks and write them only after count and dimension validation."""

        plan = build_vector_index_plan(chunks)
        if not plan.candidates:
            return VectorIndexResult(plan=plan, indexed_count=0)
        embeddings = self._embedder.embed_texts([chunk.content for chunk in plan.candidates])
        if len(embeddings) != len(plan.candidates):
            raise ValueError("embedding count must match the number of index candidates")
        records = [
            VectorRecord.from_source(chunk, embedding)
            for chunk, embedding in zip(plan.candidates, embeddings, strict=True)
        ]
        self._repository.ensure_collection()
        self._repository.upsert(records)
        return VectorIndexResult(plan=plan, indexed_count=len(records))


def _exclusion_reason(chunk: VectorSourceChunk) -> str | None:
    """Explain why a record is outside the trusted policy vector index."""

    if chunk.review_status != "approved":
        return "review_status is not approved"
    if chunk.document_status != "active":
        return "document_status is not active"
    if chunk.evidence_layer != "policy_compliance":
        return "evidence_layer is not policy_compliance"
    return None
