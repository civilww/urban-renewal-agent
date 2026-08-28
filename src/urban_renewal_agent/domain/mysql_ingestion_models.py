"""Data-only contracts passed from the ingestion use case to the MySQL writer."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class MysqlSectionWrite:
    """One source section or legal clause prepared for `document_sections`."""

    id: str
    ordinal: int
    heading: str | None
    page_number: int | None
    clause_label: str | None


@dataclass(frozen=True)
class MysqlChunkWrite:
    """One source-grounded text block prepared for `document_chunks`."""

    id: str
    section_id: str
    ordinal: int
    content: str
    char_start: int
    char_end: int


@dataclass(frozen=True)
class MysqlDocumentWrite:
    """Everything required to write one approved document in one transaction."""

    ingestion_run_id: str
    document_id: str
    title: str
    document_type: str
    city: str
    issuer: str | None
    document_number: str | None
    source_url: str
    status: str
    review_status: str
    evidence_layer: str
    last_verified_at: date | None
    version_id: str
    file_name: str
    file_hash: str
    mime_type: str
    published_at: date | None
    last_amended_at: date | None
    effective_from: date | None
    effective_to: date | None
    parser_name: str
    sections: tuple[MysqlSectionWrite, ...]
    chunks: tuple[MysqlChunkWrite, ...]


@dataclass(frozen=True)
class MysqlWritePlan:
    """A fully validated plan; constructing it performs no database I/O."""

    documents: tuple[MysqlDocumentWrite, ...]

    @property
    def summary(self) -> dict[str, int]:
        """Return counts useful for dry-run output and tests."""

        return {
            "documents": len(self.documents),
            "sections": sum(len(document.sections) for document in self.documents),
            "chunks": sum(len(document.chunks) for document in self.documents),
        }
