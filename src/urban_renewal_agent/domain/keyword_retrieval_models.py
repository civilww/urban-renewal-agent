"""Data contracts for traceable, keyword-first policy retrieval."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class KeywordSearchRequest:
    """One user request for policy evidence from the local MySQL fact source."""

    query: str
    city: str = "上海市"
    limit: int = 5

    def __post_init__(self) -> None:
        if not self.query.strip():
            raise ValueError("query must not be empty")
        if not self.city.strip():
            raise ValueError("city must not be empty")
        if not 1 <= self.limit <= 10:
            raise ValueError("limit must be between 1 and 10")


@dataclass(frozen=True)
class KeywordQuery:
    """The explicit clues extracted from a user's untrusted search text."""

    raw_query: str
    document_reference: str | None
    article_label: str | None
    text_hint: str | None


@dataclass(frozen=True)
class KeywordSearchCriteria:
    """A database-safe retrieval request with geography already resolved."""

    document_reference: str | None
    article_label: str | None
    text_hint: str | None
    cities: tuple[str, ...]
    limit: int


@dataclass(frozen=True)
class EvidenceCard:
    """One source-grounded chunk and the metadata needed to cite it responsibly."""

    chunk_id: str
    content: str
    char_start: int
    char_end: int
    heading: str | None
    page_number: int | None
    clause_label: str | None
    title: str
    document_number: str | None
    issuer: str | None
    city: str
    document_status: str
    source_url: str
    file_hash: str
    published_at: date | None
    last_amended_at: date | None
    effective_from: date | None
    effective_to: date | None
    last_verified_at: date | None

    def to_dict(self) -> dict[str, str | int | None]:
        """Return JSON-ready evidence without changing any source values."""

        return {
            "chunk_id": self.chunk_id,
            "content": self.content,
            "char_start": self.char_start,
            "char_end": self.char_end,
            "heading": self.heading,
            "page_number": self.page_number,
            "clause_label": self.clause_label,
            "title": self.title,
            "document_number": self.document_number,
            "issuer": self.issuer,
            "city": self.city,
            "document_status": self.document_status,
            "source_url": self.source_url,
            "file_hash": self.file_hash,
            "published_at": _date_text(self.published_at),
            "last_amended_at": _date_text(self.last_amended_at),
            "effective_from": _date_text(self.effective_from),
            "effective_to": _date_text(self.effective_to),
            "last_verified_at": _date_text(self.last_verified_at),
        }


@dataclass(frozen=True)
class KeywordSearchResult:
    """The complete response, including an explicit ambiguity or evidence-gap signal."""

    query: str
    clarification_needed: bool
    message: str
    matches: tuple[EvidenceCard, ...]

    def to_dict(self) -> dict[str, object]:
        """Return the API response shape while preserving source-card boundaries."""

        return {
            "query": self.query,
            "clarification_needed": self.clarification_needed,
            "message": self.message,
            "matches": [match.to_dict() for match in self.matches],
        }


def _date_text(value: date | None) -> str | None:
    return value.isoformat() if value is not None else None
