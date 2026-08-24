"""Domain contracts for the local document ingestion pipeline.

These models are independent from MySQL and Milvus. They describe the
reviewable intermediate data that later writers will persist to those systems.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from typing import Any


class DocumentLayer(str, Enum):
    """The purpose a source may serve in the application."""

    POLICY_COMPLIANCE = "policy_compliance"
    RESEARCH_STRATEGY = "research_strategy"


class IngestionStatus(str, Enum):
    """Terminal state recorded for each discovered source file."""

    PROCESSED = "processed"
    SKIPPED = "skipped"
    REJECTED = "rejected"
    FAILED = "failed"


@dataclass(frozen=True)
class ParsedSection:
    """Text extracted from one source location, normally one PDF page."""

    ordinal: int
    text: str
    page_number: int | None = None
    location_label: str | None = None
    source_char_start: int = 0
    chapter_label: str | None = None
    section_label: str | None = None
    clause_label: str | None = None


@dataclass(frozen=True)
class ParsedDocument:
    """A parser result before the text is divided into retrieval chunks."""

    parser_name: str
    sections: tuple[ParsedSection, ...]


@dataclass(frozen=True)
class DocumentRecord:
    """One auditable document row in the generated manifest."""

    id: str
    source_path: str
    file_name: str
    title_suggestion: str
    file_hash: str
    mime_type: str
    parser_name: str | None
    document_type_suggestion: str
    layer: DocumentLayer
    eligible_for_policy_retrieval: bool
    status: IngestionStatus
    error_code: str | None = None
    error_message: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Return JSON-ready data while keeping enums readable."""

        result = asdict(self)
        result["layer"] = self.layer.value
        result["status"] = self.status.value
        return result


@dataclass(frozen=True)
class ChunkRecord:
    """A retrieval-ready text slice that retains its exact source location."""

    id: str
    document_id: str
    document_file_hash: str
    source_path: str
    section_ordinal: int
    chunk_ordinal: int
    content: str
    char_start: int
    char_end: int
    page_number: int | None
    location_label: str
    layer: DocumentLayer
    eligible_for_policy_retrieval: bool
    chapter_label: str | None = None
    section_label: str | None = None
    clause_label: str | None = None

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["layer"] = self.layer.value
        return result


@dataclass(frozen=True)
class IngestionResult:
    """In-memory result returned by the use case and written as JSONL."""

    documents: tuple[DocumentRecord, ...]
    chunks: tuple[ChunkRecord, ...]

    @property
    def summary(self) -> dict[str, int]:
        """Provide a compact, stable summary for command-line reporting."""

        counts = {status.value: 0 for status in IngestionStatus}
        for document in self.documents:
            counts[document.status.value] += 1
        counts["chunks"] = len(self.chunks)
        return counts
