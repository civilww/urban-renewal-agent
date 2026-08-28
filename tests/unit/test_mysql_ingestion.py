"""Tests for the reviewed-artifact to MySQL write boundary."""

from __future__ import annotations

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from urban_renewal_agent.application.mysql_ingestion import build_write_plan
from urban_renewal_agent.config import MysqlSettings
from urban_renewal_agent.domain.mysql_ingestion_models import (
    MysqlChunkWrite,
    MysqlDocumentWrite,
    MysqlSectionWrite,
    MysqlWritePlan,
)
from urban_renewal_agent.infrastructure.mysql_ingestion_repository import MysqlIngestionRepository


class MysqlWritePlanTests(unittest.TestCase):
    """Prove that only reviewed policy artifacts can become database writes."""

    def test_approved_policy_is_planned_but_research_and_draft_are_excluded(self) -> None:
        """Build a plan from mixed records and retain only the approved policy document."""

        with TemporaryDirectory() as directory:
            root = Path(directory)
            manifest_path = root / "manifest.jsonl"
            documents_path = root / "documents.jsonl"
            chunks_path = root / "chunks.jsonl"
            _write_jsonl(
                manifest_path,
                [
                    _metadata("policy-001", review_status="approved", layer="policy_compliance"),
                    _metadata("research-001", review_status="draft", layer="research_strategy"),
                    _metadata("policy-draft", review_status="draft", layer="policy_compliance"),
                ],
            )
            _write_jsonl(documents_path, [_parsed_document("policy-001")])
            _write_jsonl(chunks_path, [_chunk("policy-001", clause_label="第十条")])

            plan = build_write_plan(
                manifest_path=manifest_path,
                documents_path=documents_path,
                chunks_path=chunks_path,
            )

        self.assertEqual(plan.summary, {"documents": 1, "sections": 1, "chunks": 1})
        document = plan.documents[0]
        self.assertEqual(document.document_id, "policy-001")
        self.assertEqual(document.city, "全国")
        self.assertEqual(document.review_status, "approved")
        self.assertEqual(document.evidence_layer, "policy_compliance")
        self.assertEqual(document.sections[0].clause_label, "第十条")

    def test_document_hash_mismatch_is_rejected_before_database_connection(self) -> None:
        """Reject a changed parsed file rather than writing mismatched metadata."""

        with TemporaryDirectory() as directory:
            root = Path(directory)
            manifest_path, documents_path, chunks_path = _write_valid_artifacts(root)
            _write_jsonl(documents_path, [_parsed_document("policy-001", file_hash="different-hash")])

            with self.assertRaisesRegex(ValueError, "File hash mismatch"):
                build_write_plan(
                    manifest_path=manifest_path,
                    documents_path=documents_path,
                    chunks_path=chunks_path,
                )

    def test_chunk_hash_mismatch_is_rejected_before_database_connection(self) -> None:
        """Reject chunks that cannot be tied to the reviewed source file."""

        with TemporaryDirectory() as directory:
            root = Path(directory)
            manifest_path, documents_path, chunks_path = _write_valid_artifacts(root)
            _write_jsonl(chunks_path, [_chunk("policy-001", document_file_hash="different-hash")])

            with self.assertRaisesRegex(ValueError, "Chunk hash mismatch"):
                build_write_plan(
                    manifest_path=manifest_path,
                    documents_path=documents_path,
                    chunks_path=chunks_path,
                )


class MysqlIngestionRepositoryTests(unittest.TestCase):
    """Prove the writer commits complete documents and records failed writes."""

    def test_successful_document_write_commits_its_transaction(self) -> None:
        """A complete write begins and commits exactly one document transaction."""

        connection = _FakeConnection()
        repository = MysqlIngestionRepository(_settings(), connection_factory=lambda: connection)

        written = repository.write_plan(MysqlWritePlan(documents=(_document_write(),)))

        self.assertEqual(written, 1)
        self.assertEqual(connection.begin_count, 1)
        self.assertEqual(connection.commit_count, 1)
        self.assertEqual(connection.rollback_count, 0)
        self.assertTrue(connection.closed)
        document_write = next(
            parameters
            for query, parameters in connection.executed
            if "INSERT INTO documents" in query
        )
        self.assertEqual(document_write[8:10], ("approved", "policy_compliance"))

    def test_failed_sql_write_rolls_back_and_records_failure(self) -> None:
        """A failed SQL statement rolls back the document then commits its failure audit."""

        connection = _FakeConnection(fail_document_upsert=True)
        repository = MysqlIngestionRepository(_settings(), connection_factory=lambda: connection)

        with self.assertRaisesRegex(RuntimeError, "simulated SQL failure"):
            repository.write_plan(MysqlWritePlan(documents=(_document_write(),)))

        self.assertEqual(connection.begin_count, 1)
        self.assertEqual(connection.rollback_count, 1)
        self.assertEqual(connection.commit_count, 1)
        self.assertTrue(connection.closed)
        failure_records = [
            parameters
            for query, parameters in connection.executed
            if "INSERT INTO ingestion_runs" in query and parameters[2] == "failed"
        ]
        self.assertEqual(len(failure_records), 1)
        self.assertIsNone(failure_records[0][1])


class _FakeCursor:
    """Minimal DB-API cursor that captures SQL without touching MySQL."""

    def __init__(self, connection: _FakeConnection) -> None:
        self._connection = connection

    def __enter__(self):
        return self

    def __exit__(self, exc_type: object, exc_value: object, traceback: object) -> None:
        return None

    def execute(self, query: str, parameters: tuple[Any, ...]) -> None:
        if self._connection.fail_document_upsert and "INSERT INTO documents" in query:
            raise RuntimeError("simulated SQL failure")
        self._connection.executed.append((query, parameters))


class _FakeConnection:
    """Minimal connection fake used to test transaction calls deterministically."""

    def __init__(self, *, fail_document_upsert: bool = False) -> None:
        self.fail_document_upsert = fail_document_upsert
        self.begin_count = 0
        self.commit_count = 0
        self.rollback_count = 0
        self.closed = False
        self.executed: list[tuple[str, tuple[Any, ...]]] = []

    def begin(self) -> None:
        self.begin_count += 1

    def cursor(self) -> _FakeCursor:
        return _FakeCursor(self)

    def commit(self) -> None:
        self.commit_count += 1

    def rollback(self) -> None:
        self.rollback_count += 1

    def close(self) -> None:
        self.closed = True


def _write_valid_artifacts(root: Path) -> tuple[Path, Path, Path]:
    """Create one internally consistent reviewed document for a focused test."""

    manifest_path = root / "manifest.jsonl"
    documents_path = root / "documents.jsonl"
    chunks_path = root / "chunks.jsonl"
    _write_jsonl(manifest_path, [_metadata("policy-001", review_status="approved", layer="policy_compliance")])
    _write_jsonl(documents_path, [_parsed_document("policy-001")])
    _write_jsonl(chunks_path, [_chunk("policy-001")])
    return manifest_path, documents_path, chunks_path


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    """Serialize test rows as the same JSONL format used by the ingestion pipeline."""

    path.write_text("\n".join(json.dumps(row, ensure_ascii=False) for row in rows), encoding="utf-8")


def _metadata(document_id: str, *, review_status: str, layer: str) -> dict[str, Any]:
    """Return the smallest reviewed metadata record accepted by the planner."""

    return {
        "document_id": document_id,
        "file_hash": "file-hash-001",
        "title": "测试规划文件",
        "document_type": "law",
        "layer": layer,
        "issuer": "测试机关",
        "document_number": "测试令第1号",
        "official_source_url": "https://example.com/policy",
        "document_status": "active",
        "jurisdiction": "national",
        "review_status": review_status,
    }


def _parsed_document(document_id: str, *, file_hash: str = "file-hash-001") -> dict[str, Any]:
    """Return the parser artifact matching one test metadata record."""

    return {
        "id": document_id,
        "file_hash": file_hash,
        "file_name": "测试规划文件.txt",
        "mime_type": "text/plain",
        "parser_name": "plain_text",
    }


def _chunk(
    document_id: str,
    *,
    document_file_hash: str = "file-hash-001",
    clause_label: str | None = None,
) -> dict[str, Any]:
    """Return one structured source block, optionally marked with a legal article label."""

    return {
        "id": f"chunk-{document_id}",
        "document_id": document_id,
        "document_file_hash": document_file_hash,
        "chunk_ordinal": 1,
        "section_ordinal": 1,
        "content": "第十条 测试正文。",
        "char_start": 0,
        "char_end": 9,
        "chapter_label": "第一章",
        "section_label": None,
        "location_label": "第一章 / 第十条",
        "page_number": None,
        "clause_label": clause_label,
    }


def _settings() -> MysqlSettings:
    """Return harmless placeholder settings because fake tests never open a network connection."""

    return MysqlSettings(
        host="127.0.0.1",
        port=3306,
        database="urban_renewal_agent_test",
        user="test_user",
        password="test_password",
    )


def _document_write() -> MysqlDocumentWrite:
    """Return a fully populated one-document write plan for repository transaction tests."""

    section = MysqlSectionWrite(
        id="section-001",
        ordinal=1,
        heading="第一章",
        page_number=None,
        clause_label="第十条",
    )
    chunk = MysqlChunkWrite(
        id="chunk-001",
        section_id=section.id,
        ordinal=1,
        content="第十条 测试正文。",
        char_start=0,
        char_end=9,
    )
    return MysqlDocumentWrite(
        ingestion_run_id="run-001",
        document_id="document-001",
        title="测试规划文件",
        document_type="law",
        city="全国",
        issuer="测试机关",
        document_number="测试令第1号",
        source_url="https://example.com/policy",
        status="active",
        review_status="approved",
        evidence_layer="policy_compliance",
        last_verified_at=None,
        version_id="version-001",
        file_name="测试规划文件.txt",
        file_hash="file-hash-001",
        mime_type="text/plain",
        published_at=None,
        last_amended_at=None,
        effective_from=None,
        effective_to=None,
        parser_name="plain_text",
        sections=(section,),
        chunks=(chunk,),
    )


if __name__ == "__main__":
    unittest.main()
