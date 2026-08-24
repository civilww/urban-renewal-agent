"""Data contracts for safe, citation-validated policy answers."""

from __future__ import annotations

from dataclasses import dataclass

from urban_renewal_agent.domain.keyword_retrieval_models import EvidenceCard


# 疑惑点：设计这么个类，是干嘛的，怎么用的
@dataclass(frozen=True)
class GroundedAnswerRequest:
    """One answer request whose supporting evidence is limited to the retrieval result."""

    query: str
    city: str = "上海市"
    limit: int = 5

    def __post_init__(self) -> None:
        if not self.query.strip():
            raise ValueError("query must not be empty")
        if not self.city.strip():
            raise ValueError("city must not be empty")
        if not 1 <= self.limit <= 5:
            raise ValueError("limit must be between 1 and 5")


@dataclass(frozen=True)
class CitationValidation:
    """The audit result for citations in one legacy free-text model response."""

    is_valid: bool
    cited_chunk_ids: tuple[str, ...]
    invalid_chunk_ids: tuple[str, ...]
    message: str


@dataclass(frozen=True)
class StructuredClaim:
    """One concise, source-bounded claim with its explicit allowed evidence IDs."""

    text: str
    citation_ids: tuple[str, ...]


@dataclass(frozen=True)
class StructuredAnswer:
    """A bounded set of model claims that must be validated before user-facing rendering."""

    claims: tuple[StructuredClaim, ...]


@dataclass(frozen=True)
class StructuredAnswerValidation:
    """The parse and source-ID validation result for one untrusted JSON model response."""

    is_valid: bool
    answer: StructuredAnswer | None
    unknown_citation_ids: tuple[str, ...]
    message: str


@dataclass(frozen=True)
class GroundedAnswer:
    """A safe response state plus the MySQL source cards users can independently inspect."""

    query: str
    status: str
    answer: str
    message: str
    retrieval_mode: str
    citations: tuple[EvidenceCard, ...]

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-ready response that always keeps citations separate from prose."""

        return {
            "query": self.query,
            "status": self.status,
            "answer": self.answer,
            "message": self.message,
            "retrieval_mode": self.retrieval_mode,
            "citations": [citation.to_dict() for citation in self.citations],
        }
