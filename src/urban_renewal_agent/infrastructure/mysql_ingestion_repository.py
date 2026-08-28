"""MySQL implementation of the approved-document write plan."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any

import pymysql

from urban_renewal_agent.config import MysqlSettings
from urban_renewal_agent.domain.mysql_ingestion_models import MysqlDocumentWrite, MysqlWritePlan


class MysqlIngestionRepository:
    """Execute one approved document write at a time with transaction boundaries."""

    def __init__(
        self,
        settings: MysqlSettings,
        *,
        connection_factory: Callable[[], Any] | None = None,
    ) -> None:
        self._settings = settings
        self._connection_factory = connection_factory or self._connect

    def write_plan(self, plan: MysqlWritePlan) -> int:
        """Write all planned documents; each document either commits fully or rolls back."""

        connection = self._connection_factory()
        written = 0
        try:
            for document in plan.documents:
                self._write_document(connection, document)
                written += 1
        finally:
            connection.close()
        return written

    def _connect(self) -> Any:
        return pymysql.connect(
            host=self._settings.host,
            port=self._settings.port,
            database=self._settings.database,
            user=self._settings.user,
            password=self._settings.password,
            charset="utf8mb4",
            autocommit=False,
        )

    def _write_document(self, connection: Any, document: MysqlDocumentWrite) -> None:
        try:
            connection.begin()
            with connection.cursor() as cursor:
                self._upsert_document(cursor, document)
                self._upsert_version(cursor, document)
                self._start_run(cursor, document)
                for section in document.sections:
                    self._upsert_section(cursor, document, section)
                for chunk in document.chunks:
                    self._upsert_chunk(cursor, document, chunk)
                self._finish_run(cursor, document, status="succeeded", error_message=None)
            connection.commit()
        except Exception as error:
            connection.rollback()
            self._record_failure(connection, document, str(error))
            raise

    def _start_run(self, cursor: Any, document: MysqlDocumentWrite) -> None:
        cursor.execute(
            """
            INSERT INTO ingestion_runs (id, document_version_id, status, parser_name)
            VALUES (%s, %s, %s, %s)
            """,
            (document.ingestion_run_id, document.version_id, "running", document.parser_name),
        )

    def _upsert_document(self, cursor: Any, document: MysqlDocumentWrite) -> None:
        cursor.execute(
            """
            INSERT INTO documents
                (id, title, document_type, city, issuer, document_number, source_url, status,
                 review_status, evidence_layer, last_verified_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                title = VALUES(title), document_type = VALUES(document_type), city = VALUES(city),
                issuer = VALUES(issuer), document_number = VALUES(document_number),
                source_url = VALUES(source_url), status = VALUES(status),
                review_status = VALUES(review_status), evidence_layer = VALUES(evidence_layer),
                last_verified_at = VALUES(last_verified_at)
            """,
            (
                document.document_id,
                document.title,
                document.document_type,
                document.city,
                document.issuer,
                document.document_number,
                document.source_url,
                document.status,
                document.review_status,
                document.evidence_layer,
                document.last_verified_at,
            ),
        )

    def _upsert_version(self, cursor: Any, document: MysqlDocumentWrite) -> None:
        cursor.execute(
            """
            INSERT INTO document_versions
                (id, document_id, file_name, file_hash, mime_type, published_at, last_amended_at,
                 effective_from, effective_to)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                file_name = VALUES(file_name), mime_type = VALUES(mime_type),
                published_at = VALUES(published_at), last_amended_at = VALUES(last_amended_at),
                effective_from = VALUES(effective_from), effective_to = VALUES(effective_to)
            """,
            (
                document.version_id,
                document.document_id,
                document.file_name,
                document.file_hash,
                document.mime_type,
                document.published_at,
                document.last_amended_at,
                document.effective_from,
                document.effective_to,
            ),
        )

    def _upsert_section(self, cursor: Any, document: MysqlDocumentWrite, section: Any) -> None:
        cursor.execute(
            """
            INSERT INTO document_sections
                (id, document_version_id, ordinal, heading, page_number, clause_label)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                heading = VALUES(heading), page_number = VALUES(page_number),
                clause_label = VALUES(clause_label)
            """,
            (
                section.id,
                document.version_id,
                section.ordinal,
                section.heading,
                section.page_number,
                section.clause_label,
            ),
        )

    def _upsert_chunk(self, cursor: Any, document: MysqlDocumentWrite, chunk: Any) -> None:
        cursor.execute(
            """
            INSERT INTO document_chunks
                (id, document_version_id, section_id, ordinal, content, char_start, char_end)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                section_id = VALUES(section_id), content = VALUES(content),
                char_start = VALUES(char_start), char_end = VALUES(char_end)
            """,
            (
                chunk.id,
                document.version_id,
                chunk.section_id,
                chunk.ordinal,
                chunk.content,
                chunk.char_start,
                chunk.char_end,
            ),
        )

    def _finish_run(
        self,
        cursor: Any,
        document: MysqlDocumentWrite,
        *,
        status: str,
        error_message: str | None,
    ) -> None:
        cursor.execute(
            """
            UPDATE ingestion_runs
            SET status = %s, finished_at = %s, error_message = %s
            WHERE id = %s
            """,
            (status, datetime.now(timezone.utc), error_message, document.ingestion_run_id),
        )

    def _record_failure(self, connection: Any, document: MysqlDocumentWrite, error_message: str) -> None:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO ingestion_runs
                    (id, document_version_id, status, parser_name, finished_at, error_message)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    status = VALUES(status), finished_at = VALUES(finished_at),
                    error_message = VALUES(error_message)
                """,
                (
                    document.ingestion_run_id,
                    None,
                    "failed",
                    document.parser_name,
                    datetime.now(timezone.utc),
                    error_message,
                ),
            )
        connection.commit()
