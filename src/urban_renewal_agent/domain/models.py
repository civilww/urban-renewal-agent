"""Core domain models shared by the retrieval and citation layers."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class QueryKind(str, Enum):
    FUNDAMENTAL = "fundamental"
    DOCUMENT = "document"


class RetrievalMode(str, Enum):
    KNOWLEDGE_CARD = "knowledge_card"
    KEYWORD_ONLY = "keyword_only"
    HYBRID = "hybrid"


@dataclass(frozen=True)
class RankedCandidate:
    """A document chunk or knowledge card returned by one retrieval channel."""

    identifier: str
    source: str
    rank: int


@dataclass(frozen=True)
class FusedCandidate:
    """A candidate after reciprocal-rank fusion."""

    identifier: str
    score: float
    sources: tuple[str, ...]
