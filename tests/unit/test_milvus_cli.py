"""Tests for explicit dry-run and real-run behavior of the Milvus CLI helper."""

from __future__ import annotations

import unittest

from urban_renewal_agent.domain.vector_models import VectorSourceChunk
from urban_renewal_agent.ingestion.milvus_cli import run_vector_indexing


class MilvusCliTests(unittest.TestCase):
    """Keep the irreversible vector write behind an inspectable dry-run switch."""

    def test_dry_run_reports_candidates_without_using_embedder_or_repository(self) -> None:
        result = run_vector_indexing([_chunk()], dry_run=True)

        self.assertEqual(result.plan.summary, {"candidates": 1, "excluded": 0})
        self.assertEqual(result.indexed_count, 0)

    def test_real_run_requires_explicit_dependencies(self) -> None:
        with self.assertRaisesRegex(ValueError, "embedder and repository"):
            run_vector_indexing([_chunk()], dry_run=False)


def _chunk() -> VectorSourceChunk:
    """Create one trusted source block for the CLI boundary tests."""

    return VectorSourceChunk(
        chunk_id="chunk-001",
        document_id="document-001",
        document_version_id="version-001",
        content="居住区公共服务设施应合理配置。",
        city="全国",
        document_type="standard",
        document_status="active",
        review_status="approved",
        evidence_layer="policy_compliance",
    )
