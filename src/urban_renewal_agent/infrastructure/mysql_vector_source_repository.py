"""Read active source chunks from MySQL for the trusted Milvus indexing boundary."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pymysql

from urban_renewal_agent.config import MysqlSettings
from urban_renewal_agent.domain.vector_models import VectorSourceChunk


class MysqlVectorSourceRepository:
    """Read only active chunks already admitted to the policy fact source."""

    def __init__(
        self,
        settings: MysqlSettings,
        *,
        connection_factory: Callable[[], Any] | None = None,
    ) -> None:
        self._settings = settings
        self._connection_factory = connection_factory or self._connect

    def fetch_vector_source_chunks(self) -> list[VectorSourceChunk]:
        """Return active MySQL chunks with the metadata required by the vector index plan."""

        connection = self._connection_factory()
        try:
            with connection.cursor() as cursor:
                cursor.execute(_ACTIVE_POLICY_CHUNKS_STATEMENT)
                rows = cursor.fetchall()
        finally:
            connection.close()
        return [_row_to_vector_source(row) for row in rows]

    def _connect(self) -> Any:
        """Open one read-only-style connection; this repository never executes mutations."""

        return pymysql.connect(
            host=self._settings.host,
            port=self._settings.port,
            database=self._settings.database,
            user=self._settings.user,
            password=self._settings.password,
            charset="utf8mb4",
            autocommit=True,
        )


_ACTIVE_POLICY_CHUNKS_STATEMENT = """
    SELECT
        c.id,
        d.id,
        v.id,
        c.content,
        d.city,
        d.document_type,
        d.status,
        d.review_status,
        d.evidence_layer
    FROM document_chunks AS c
    INNER JOIN document_versions AS v ON v.id = c.document_version_id
    INNER JOIN documents AS d ON d.id = v.document_id
    WHERE d.status = 'active'
      AND d.review_status = 'approved'
      AND d.evidence_layer = 'policy_compliance'
    ORDER BY d.title ASC, c.ordinal ASC
"""


def _row_to_vector_source(row: tuple[Any, ...]) -> VectorSourceChunk:
    """Mark fact-source rows as approved policy because MySQL ingestion enforced that boundary."""

    return VectorSourceChunk(
        chunk_id=str(row[0]),
        document_id=str(row[1]),
        document_version_id=str(row[2]),
        content=str(row[3]),
        city=str(row[4]),
        document_type=str(row[5]),
        document_status=str(row[6]),
        review_status=str(row[7]),
        evidence_layer=str(row[8]),
    )
