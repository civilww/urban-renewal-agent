"""Read-only, parameterized MySQL retrieval for policy evidence cards."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pymysql

from urban_renewal_agent.config import MysqlSettings
from urban_renewal_agent.domain.keyword_retrieval_models import (
    EvidenceCard,
    KeywordSearchCriteria,
)


class MysqlKeywordRepository:
    """Read active policy chunks and their citation metadata from MySQL only."""

    def __init__(
        self,
        settings: MysqlSettings,
        *,
        connection_factory: Callable[[], Any] | None = None,
    ) -> None:
        self._settings = settings
        self._connection_factory = connection_factory or self._connect

    def search(self, criteria: KeywordSearchCriteria) -> list[EvidenceCard]:
        """Execute one parameterized SELECT and map rows into evidence cards."""

        statement, parameters = _build_search_statement(criteria)
        connection = self._connection_factory()
        try:
            with connection.cursor() as cursor:
                cursor.execute(statement, parameters)
                rows = cursor.fetchall()
        finally:
            connection.close()
        return [_row_to_evidence(row) for row in rows]


    def find_by_chunk_ids(self, chunk_ids: tuple[str, ...], cities: tuple[str, ...]) -> list[EvidenceCard]:
        """Return active citation cards by vector-supplied IDs, preserving MySQL as source of truth."""

        if not chunk_ids:
            return []
        statement, parameters = _build_chunk_lookup_statement(chunk_ids, cities)
        connection = self._connection_factory()
        try:
            with connection.cursor() as cursor:
                cursor.execute(statement, parameters)
                rows = cursor.fetchall()
        finally:
            connection.close()
        return [_row_to_evidence(row) for row in rows]
    def _connect(self) -> Any:
        return pymysql.connect(
            host=self._settings.host,
            port=self._settings.port,
            database=self._settings.database,
            user=self._settings.user,
            password=self._settings.password,
            charset="utf8mb4",
            autocommit=True,
        )


def _build_search_statement(criteria: KeywordSearchCriteria) -> tuple[str, tuple[Any, ...]]:
    """Build SQL predicates from explicit clues; values always remain parameters."""

    predicates = ["d.status = %s", f"d.city IN ({', '.join('%s' for _ in criteria.cities)})"]
    parameters: list[Any] = ["active", *criteria.cities]
    if criteria.document_reference is not None:
        predicates.append("REPLACE(REPLACE(REPLACE(UPPER(COALESCE(d.document_number, '')), ' ', ''), '〔', '['), '〕', ']') = %s")
        parameters.append(criteria.document_reference)
    if criteria.article_label is not None:
        predicates.append("s.clause_label = %s")
        parameters.append(criteria.article_label)
    if criteria.text_hint is not None:
        like = f"%{criteria.text_hint}%"
        predicates.append("(d.title LIKE %s OR d.document_number LIKE %s OR c.content LIKE %s)")
        parameters.extend((like, like, like))
    statement = f"""
        SELECT
            c.id, c.content, c.char_start, c.char_end,
            s.heading, s.page_number, s.clause_label,
            d.title, d.document_number, d.issuer, d.city, d.status, d.source_url,
            v.file_hash, v.published_at, v.last_amended_at, v.effective_from, v.effective_to,
            d.last_verified_at
        FROM document_chunks AS c
        INNER JOIN document_versions AS v ON v.id = c.document_version_id
        INNER JOIN documents AS d ON d.id = v.document_id
        LEFT JOIN document_sections AS s ON s.id = c.section_id
        WHERE {' AND '.join(predicates)}
        ORDER BY d.title ASC, s.ordinal ASC, c.ordinal ASC
        LIMIT %s
    """
    parameters.append(criteria.limit)
    return statement, tuple(parameters)


def _build_chunk_lookup_statement(
    chunk_ids: tuple[str, ...], cities: tuple[str, ...]
) -> tuple[str, tuple[Any, ...]]:
    """Select only active source cards for vector IDs; MySQL remains the citation authority."""

    city_placeholders = ", ".join("%s" for _ in cities)
    id_placeholders = ", ".join("%s" for _ in chunk_ids)
    field_order_placeholders = ", ".join("%s" for _ in chunk_ids)
    statement = f"""
        SELECT
            c.id, c.content, c.char_start, c.char_end,
            s.heading, s.page_number, s.clause_label,
            d.title, d.document_number, d.issuer, d.city, d.status, d.source_url,
            v.file_hash, v.published_at, v.last_amended_at, v.effective_from, v.effective_to,
            d.last_verified_at
        FROM document_chunks AS c
        INNER JOIN document_versions AS v ON v.id = c.document_version_id
        INNER JOIN documents AS d ON d.id = v.document_id
        LEFT JOIN document_sections AS s ON s.id = c.section_id
        WHERE d.status = %s
          AND d.city IN ({city_placeholders})
          AND c.id IN ({id_placeholders})
        ORDER BY FIELD(c.id, {field_order_placeholders})
    """
    return statement, ("active", *cities, *chunk_ids, *chunk_ids)

def _row_to_evidence(row: tuple[Any, ...]) -> EvidenceCard:
    """Convert one selected database row into a typed, citation-ready card."""

    return EvidenceCard(
        chunk_id=row[0],
        content=row[1],
        char_start=row[2],
        char_end=row[3],
        heading=row[4],
        page_number=row[5],
        clause_label=row[6],
        title=row[7],
        document_number=row[8],
        issuer=row[9],
        city=row[10],
        document_status=row[11],
        source_url=row[12],
        file_hash=row[13],
        published_at=row[14],
        last_amended_at=row[15],
        effective_from=row[16],
        effective_to=row[17],
        last_verified_at=row[18],
    )
