"""Tests for trusted vector-index planning and semantic recall orchestration."""

from __future__ import annotations

import unittest

from urban_renewal_agent.application.semantic_retrieval import SemanticRetrievalService
from urban_renewal_agent.application.vector_indexing import (
    VectorIndexingService,
    build_vector_index_plan,
)
from urban_renewal_agent.domain.vector_models import (
    BGE_SMALL_ZH_DIMENSION,
    SemanticSearchRequest,
    VectorHit,
    VectorSearchCriteria,
    VectorSourceChunk,
)


class VectorIndexPlanTests(unittest.TestCase):
    """Prove that semantic indexing keeps the same review boundary as MySQL ingestion."""

    def test_only_approved_active_policy_chunks_become_candidates(self) -> None:
        plan = build_vector_index_plan(
            [
                _chunk("approved"),
                _chunk("draft", review_status="draft"),
                _chunk("research", evidence_layer="research_strategy"),
                _chunk("expired", document_status="expired"),
            ]
        )

        self.assertEqual([chunk.chunk_id for chunk in plan.candidates], ["chunk-approved"])
        self.assertEqual(plan.summary, {"candidates": 1, "excluded": 3})
        self.assertEqual(plan.excluded[0].reason, "review_status is not approved")

    def test_duplicate_chunk_identifiers_are_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "duplicate chunk_id"):
            build_vector_index_plan([_chunk("same"), _chunk("same")])


class VectorIndexingServiceTests(unittest.TestCase):
    """Prove vector writes happen only after embedding output has been checked."""

    def test_service_writes_vectors_that_keep_the_mysql_chunk_id(self) -> None:
        repository = _FakeVectorRepository()
        result = VectorIndexingService(_FakeEmbedder(), repository).index_chunks([_chunk("approved")])

        self.assertEqual(result.indexed_count, 1)
        self.assertTrue(repository.collection_ensured)
        self.assertEqual(repository.written[0].chunk_id, "chunk-approved")
        self.assertEqual(len(repository.written[0].embedding), BGE_SMALL_ZH_DIMENSION)

    def test_wrong_vector_dimension_stops_before_repository_write(self) -> None:
        repository = _FakeVectorRepository()

        with self.assertRaisesRegex(ValueError, "embedding must contain 512"):
            VectorIndexingService(_FakeEmbedder(dimension=511), repository).index_chunks([_chunk("approved")])

        self.assertFalse(repository.collection_ensured)
        self.assertEqual(repository.written, [])


class SemanticRetrievalServiceTests(unittest.TestCase):
    """Prove natural language recall sends a normalized vector and a Shanghai-plus-national scope."""

    def test_search_keeps_shanghai_and_national_policy_scope(self) -> None:
        repository = _FakeSemanticRepository()
        matches = SemanticRetrievalService(_FakeEmbedder(), repository).search(
            SemanticSearchRequest(query="居住区公共服务设施配置", city="上海市", limit=3)
        )

        self.assertEqual(repository.criteria.cities, ("上海市", "全国"))
        self.assertEqual(repository.criteria.limit, 3)
        self.assertEqual(len(repository.criteria.query_embedding), BGE_SMALL_ZH_DIMENSION)
        self.assertEqual(matches[0].chunk_id, "chunk-approved")


class _FakeEmbedder:
    """Return predictable vectors without downloading a real model during unit tests."""

    def __init__(self, *, dimension: int = BGE_SMALL_ZH_DIMENSION) -> None:
        self._dimension = dimension

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [[0.1] * self._dimension for _ in texts]


class _FakeVectorRepository:
    """Capture writes without opening Milvus."""

    def __init__(self) -> None:
        self.collection_ensured = False
        self.written = []

    def ensure_collection(self) -> None:
        self.collection_ensured = True

    def upsert(self, records: list[object]) -> None:
        self.written.extend(records)


class _FakeSemanticRepository:
    """Capture semantic criteria and return a source-linked hit."""

    def __init__(self) -> None:
        self.criteria: VectorSearchCriteria | None = None

    def search(self, criteria: VectorSearchCriteria) -> list[VectorHit]:
        self.criteria = criteria
        return [
            VectorHit(
                chunk_id="chunk-approved",
                score=0.99,
                document_id="document-approved",
                document_version_id="version-approved",
                city="全国",
                document_type="standard",
                document_status="active",
            )
        ]


def _chunk(
    suffix: str,
    *,
    review_status: str = "approved",
    evidence_layer: str = "policy_compliance",
    document_status: str = "active",
) -> VectorSourceChunk:
    """Create the smallest MySQL-backed source block needed by a vector test."""

    return VectorSourceChunk(
        chunk_id=f"chunk-{suffix}",
        document_id=f"document-{suffix}",
        document_version_id=f"version-{suffix}",
        content="公共服务设施应当结合居住人口合理配置。",
        city="全国",
        document_type="standard",
        document_status=document_status,
        review_status=review_status,
        evidence_layer=evidence_layer,
    )


if __name__ == "__main__":
    unittest.main()
