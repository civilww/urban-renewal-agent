"""Data contracts for source-grounded vector indexing and semantic retrieval."""

from __future__ import annotations

from dataclasses import dataclass

BGE_SMALL_ZH_DIMENSION = 512


@dataclass(frozen=True)
class VectorSourceChunk:
    """One MySQL-backed text chunk considered for semantic indexing."""

    chunk_id: str
    document_id: str
    document_version_id: str
    content: str
    city: str
    document_type: str
    document_status: str
    review_status: str
    evidence_layer: str

    def __post_init__(self) -> None:
        if not all(
            value.strip()
            for value in (
                self.chunk_id,
                self.document_id,
                self.document_version_id,
                self.content,
                self.city,
                self.document_type,
                self.document_status,
                self.review_status,
                self.evidence_layer,
            )
        ):
            raise ValueError("vector source chunk fields must not be empty")


@dataclass(frozen=True)
class ExcludedVectorChunk:
    """A source chunk deliberately kept out of the semantic index."""

    chunk_id: str
    reason: str


@dataclass(frozen=True)
class VectorIndexPlan:
    """The no-I/O decision of which MySQL chunks are eligible for Milvus."""

    candidates: tuple[VectorSourceChunk, ...]
    excluded: tuple[ExcludedVectorChunk, ...]

    @property
    def summary(self) -> dict[str, int]:
        """Return small, inspectable counts for a dry run or test."""

        return {"candidates": len(self.candidates), "excluded": len(self.excluded)}


@dataclass(frozen=True)
class VectorRecord:
    """One Milvus-ready vector preserving the MySQL chunk lookup key."""

    chunk_id: str
    document_id: str
    document_version_id: str
    city: str
    document_type: str
    document_status: str
    embedding: tuple[float, ...]

    def __post_init__(self) -> None:
        if len(self.embedding) != BGE_SMALL_ZH_DIMENSION:
            raise ValueError(f"embedding must contain {BGE_SMALL_ZH_DIMENSION} values")

    @classmethod
    def from_source(
        cls, source: VectorSourceChunk, embedding: list[float] | tuple[float, ...]
    ) -> VectorRecord:
        """Attach one validated embedding to an approved MySQL source chunk."""

        return cls(
            chunk_id=source.chunk_id,
            document_id=source.document_id,
            document_version_id=source.document_version_id,
            city=source.city,
            document_type=source.document_type,
            document_status=source.document_status,
            embedding=tuple(float(value) for value in embedding),
        )


@dataclass(frozen=True)
class VectorIndexResult:
    """The result of an index run after eligible chunks have been embedded and written."""

    plan: VectorIndexPlan
    indexed_count: int


@dataclass(frozen=True)
class SemanticSearchRequest:
    """One natural-language search request before its query vector is created."""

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
class VectorSearchCriteria:
    """A vector and safe geographic scope ready for a repository search."""

    query_embedding: tuple[float, ...]
    cities: tuple[str, ...]
    limit: int

    def __post_init__(self) -> None:
        if len(self.query_embedding) != BGE_SMALL_ZH_DIMENSION:
            raise ValueError(f"query embedding must contain {BGE_SMALL_ZH_DIMENSION} values")
        if not self.cities:
            raise ValueError("at least one city scope is required")
        if not 1 <= self.limit <= 10:
            raise ValueError("limit must be between 1 and 10")


@dataclass(frozen=True)
class VectorHit:
    """One semantic match; `chunk_id` must be resolved to source text by MySQL."""

    chunk_id: str
    score: float
    document_id: str
    document_version_id: str
    city: str
    document_type: str
    document_status: str
