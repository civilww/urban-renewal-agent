"""Tests for MySQL source-card lookup used after Milvus semantic recall."""

from __future__ import annotations

import unittest

from urban_renewal_agent.infrastructure.mysql_keyword_repository import (
    _build_chunk_lookup_statement,
)


class MysqlHybridLookupStatementTests(unittest.TestCase):
    """Keep vector-ID source lookup parameterized, active-only, scoped, and ordered."""

    def test_lookup_uses_active_scope_and_preserves_requested_id_order(self) -> None:
        statement, parameters = _build_chunk_lookup_statement(
            ("chunk-b", "chunk-a"),
            ("上海市", "全国"),
        )

        self.assertIn("d.status = %s", statement)
        self.assertIn("d.city IN (%s, %s)", statement)
        self.assertIn("c.id IN (%s, %s)", statement)
        self.assertIn("ORDER BY FIELD(c.id, %s, %s)", statement)
        self.assertEqual(
            parameters,
            ("active", "上海市", "全国", "chunk-b", "chunk-a", "chunk-b", "chunk-a"),
        )


if __name__ == "__main__":
    unittest.main()
