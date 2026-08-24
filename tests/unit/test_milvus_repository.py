"""Tests for the Milvus adapter without a running Milvus service."""

from __future__ import annotations

import unittest

from urban_renewal_agent.config import MilvusSettings
from urban_renewal_agent.domain.vector_models import (
    BGE_SMALL_ZH_DIMENSION,
    VectorRecord,
    VectorSearchCriteria,
)
from urban_renewal_agent.infrastructure.milvus_repository import MilvusVectorRepository


class MilvusVectorRepositoryTests(unittest.TestCase):
    """Keep collection schema and client calls explainable through small fakes."""

    def test_ensure_collection_uses_bge_dimension_flat_and_cosine(self) -> None:
        client = _FakeMilvusClient()
        repository = MilvusVectorRepository(_settings(), client=client, data_types=_FakeDataTypes)

        repository.ensure_collection()

        self.assertEqual(client.schema.fields[-1], ("embedding", "FLOAT_VECTOR", {"dim": 512}))
        self.assertEqual(
            client.index_params.indexes,
            [("embedding", "FLAT", "COSINE", {})],
        )
        self.assertEqual(client.created_collection, "document_chunks_bge_small_zh_v1")

    def test_upsert_preserves_chunk_id_and_excludes_source_content(self) -> None:
        client = _FakeMilvusClient()
        repository = MilvusVectorRepository(_settings(), client=client, data_types=_FakeDataTypes)

        repository.upsert([_record()])

        payload = client.upsert_calls[0][1][0]
        self.assertEqual(payload["chunk_id"], "chunk-001")
        self.assertNotIn("content", payload)
        self.assertEqual(len(payload["embedding"]), BGE_SMALL_ZH_DIMENSION)
        self.assertEqual(client.flush_calls, ["document_chunks_bge_small_zh_v1"])

    def test_search_filters_to_requested_cities_and_active_documents(self) -> None:
        client = _FakeMilvusClient()
        client.search_response = [
            [
                {
                    "distance": 0.93,
                    "entity": {
                        "chunk_id": "chunk-001",
                        "document_id": "document-001",
                        "document_version_id": "version-001",
                        "city": "全国",
                        "document_type": "standard",
                        "document_status": "active",
                    },
                }
            ]
        ]
        repository = MilvusVectorRepository(_settings(), client=client, data_types=_FakeDataTypes)

        matches = repository.search(
            VectorSearchCriteria(
                query_embedding=tuple([0.1] * BGE_SMALL_ZH_DIMENSION),
                cities=("上海市", "全国"),
                limit=3,
            )
        )

        self.assertIn('city in ["上海市", "全国"]', client.search_calls[0]["filter"])
        self.assertIn('document_status == "active"', client.search_calls[0]["filter"])
        self.assertEqual(matches[0].chunk_id, "chunk-001")


class _FakeDataTypes:
    """Small names-only substitute for pymilvus.DataType."""

    VARCHAR = "VARCHAR"
    FLOAT_VECTOR = "FLOAT_VECTOR"


class _FakeSchema:
    """Capture field declarations without importing pymilvus."""

    def __init__(self) -> None:
        self.fields = []

    def add_field(self, name: str, data_type: str, **kwargs: object) -> None:
        self.fields.append((name, data_type, kwargs))


class _FakeIndexParams:
    """Capture the index choice for a deterministic schema assertion."""

    def __init__(self) -> None:
        self.indexes = []

    def add_index(self, *, field_name: str, index_type: str, metric_type: str, params: dict[str, object]) -> None:
        self.indexes.append((field_name, index_type, metric_type, params))


class _FakeMilvusClient:
    """Minimal MilvusClient substitute for repository unit tests."""

    def __init__(self) -> None:
        self.schema = _FakeSchema()
        self.index_params = _FakeIndexParams()
        self.created_collection: str | None = None
        self.upsert_calls = []
        self.flush_calls = []
        self.search_calls = []
        self.search_response = []

    def has_collection(self, *, collection_name: str) -> bool:
        return False

    def create_schema(self, **kwargs: object) -> _FakeSchema:
        return self.schema

    def prepare_index_params(self) -> _FakeIndexParams:
        return self.index_params

    def create_collection(self, *, collection_name: str, **kwargs: object) -> None:
        self.created_collection = collection_name

    def upsert(self, *, collection_name: str, data: list[dict[str, object]]) -> None:
        self.upsert_calls.append((collection_name, data))

    def flush(self, *, collection_name: str) -> None:
        self.flush_calls.append(collection_name)

    def search(self, **kwargs: object) -> list[object]:
        self.search_calls.append(kwargs)
        return self.search_response


def _settings() -> MilvusSettings:
    """Return safe local configuration because the fake client opens no network connection."""

    return MilvusSettings(
        uri="http://127.0.0.1:19530",
        database="urban_renewal_agent",
        collection="document_chunks_bge_small_zh_v1",
        vector_dim=BGE_SMALL_ZH_DIMENSION,
    )


def _record() -> VectorRecord:
    """Return one fixed-size record whose ID is intended for MySQL source lookup."""

    return VectorRecord(
        chunk_id="chunk-001",
        document_id="document-001",
        document_version_id="version-001",
        city="全国",
        document_type="standard",
        document_status="active",
        embedding=tuple([0.1] * BGE_SMALL_ZH_DIMENSION),
    )


if __name__ == "__main__":
    unittest.main()
