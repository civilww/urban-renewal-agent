"""Tests for idempotent Milvus project database setup."""

from __future__ import annotations

import unittest

from urban_renewal_agent.config import MilvusSettings
from urban_renewal_agent.domain.vector_models import BGE_SMALL_ZH_DIMENSION
from urban_renewal_agent.infrastructure.milvus_repository import MilvusVectorRepository


class MilvusDatabaseSetupTests(unittest.TestCase):
    """Ensure a fresh Milvus server can receive the project collection without manual setup."""

    def test_creates_project_database_only_when_missing(self) -> None:
        control_client = _FakeControlClient(databases=["default"])
        repository = MilvusVectorRepository(
            _settings(),
            client=object(),
            control_client=control_client,
        )

        repository.ensure_database()

        self.assertEqual(control_client.created, ["urban_renewal_agent"])

    def test_keeps_existing_project_database_unchanged(self) -> None:
        control_client = _FakeControlClient(databases=["default", "urban_renewal_agent"])
        repository = MilvusVectorRepository(
            _settings(),
            client=object(),
            control_client=control_client,
        )

        repository.ensure_database()

        self.assertEqual(control_client.created, [])


class _FakeControlClient:
    """Capture database setup calls without connecting to Milvus."""

    def __init__(self, *, databases: list[str]) -> None:
        self.databases = databases
        self.created: list[str] = []

    def list_databases(self) -> list[str]:
        return self.databases

    def create_database(self, *, db_name: str) -> None:
        self.created.append(db_name)


def _settings() -> MilvusSettings:
    """Return local settings used by the database-initialization tests."""

    return MilvusSettings(
        uri="http://127.0.0.1:19530",
        database="urban_renewal_agent",
        collection="document_chunks_bge_small_zh_v1",
        vector_dim=BGE_SMALL_ZH_DIMENSION,
    )


if __name__ == "__main__":
    unittest.main()
