"""Tests for the MySQL-to-vector-source read boundary."""

from __future__ import annotations

import unittest
from typing import Any

from urban_renewal_agent.config import MysqlSettings
from urban_renewal_agent.infrastructure.mysql_vector_source_repository import (
    MysqlVectorSourceRepository,
)


class MysqlVectorSourceRepositoryTests(unittest.TestCase):
    """Keep Milvus input tied to active MySQL chunks without allowing write SQL."""

    def test_reads_active_policy_chunks_as_approved_vector_sources(self) -> None:
        connection = _FakeConnection(
            [
                (
                    "chunk-001",
                    "document-001",
                    "version-001",
                    "第十条 居住区应配置公共服务设施。",
                    "全国",
                    "standard",
                    "active",
                    "approved",
                    "policy_compliance",
                )
            ]
        )
        sources = MysqlVectorSourceRepository(_settings(), connection_factory=lambda: connection).fetch_vector_source_chunks()

        self.assertEqual(sources[0].chunk_id, "chunk-001")
        self.assertEqual(sources[0].review_status, "approved")
        self.assertEqual(sources[0].evidence_layer, "policy_compliance")
        self.assertIn("WHERE d.status = 'active'", connection.statement)
        self.assertIn("d.review_status = 'approved'", connection.statement)
        self.assertIn("d.evidence_layer = 'policy_compliance'", connection.statement)
        self.assertTrue(connection.closed)


class _FakeCursor:
    """Return prepared rows while capturing the one read statement."""

    def __init__(self, connection: _FakeConnection) -> None:
        self._connection = connection

    def __enter__(self):
        return self

    def __exit__(self, exc_type: object, exc_value: object, traceback: object) -> None:
        return None

    def execute(self, statement: str) -> None:
        self._connection.statement = statement

    def fetchall(self) -> list[tuple[Any, ...]]:
        return self._connection.rows


class _FakeConnection:
    """A tiny read-only DB-API fake used to avoid MySQL in unit tests."""

    def __init__(self, rows: list[tuple[Any, ...]]) -> None:
        self.rows = rows
        self.statement = ""
        self.closed = False

    def cursor(self) -> _FakeCursor:
        return _FakeCursor(self)

    def close(self) -> None:
        self.closed = True


def _settings() -> MysqlSettings:
    """Return unused placeholders because the test injects its own connection."""

    return MysqlSettings(
        host="127.0.0.1",
        port=3306,
        database="urban_renewal_agent_test",
        user="test_user",
        password="test_password",
    )


if __name__ == "__main__":
    unittest.main()
