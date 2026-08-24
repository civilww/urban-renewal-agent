"""Turn a policy search phrase into safe MySQL evidence retrieval."""

from __future__ import annotations

import re
from typing import Protocol

from urban_renewal_agent.domain.keyword_retrieval_models import (
    EvidenceCard,
    KeywordQuery,
    KeywordSearchCriteria,
    KeywordSearchRequest,
    KeywordSearchResult,
)

_ARTICLE_PATTERN = re.compile(r"第\s*[一二三四五六七八九十百千万零〇0-9]+\s*条")
_DOCUMENT_REFERENCE_PATTERNS = (
    re.compile(r"\bGB(?:/T)?\s*\d+(?:-\d{4})?\b", re.IGNORECASE),
    re.compile(r"自然资办发\s*[〔\[]?\d{4}[〕\]]?\s*\d+号?"),
    re.compile(r"住房和城乡建设部令第\s*\d+号"),
)
_SEPARATOR_PATTERN = re.compile(r"[，,。；;：:（）()\[\]【】]+")


class KeywordEvidenceRepository(Protocol):
    """The read-only store capability required by this application service."""

    def search(self, criteria: KeywordSearchCriteria) -> list[EvidenceCard]: ...


class MysqlKeywordRetrievalService:
    """Apply query interpretation and ambiguity rules before exposing evidence."""

    def __init__(self, repository: KeywordEvidenceRepository) -> None:
        self._repository = repository

    def search(self, request: KeywordSearchRequest) -> KeywordSearchResult:
        """Return source cards, or explicitly request a missing document clue."""

        query = analyze_query(request.query)
        matches = tuple(
            self._repository.search(
                KeywordSearchCriteria(
                    document_reference=query.document_reference,
                    article_label=query.article_label,
                    text_hint=query.text_hint,
                    cities=city_scopes(request.city),
                    limit=request.limit,
                )
            )
        )
        if not matches:
            return KeywordSearchResult(
                query=request.query,
                clarification_needed=False,
                message="无法确认：未检索到已审核的有效政策依据。请补充文件名、文号、标准号或原文关键词。",
                matches=(),
            )

        document_count = len({match.title for match in matches})
        only_article = query.article_label is not None and query.document_reference is None and query.text_hint is None
        if only_article and document_count > 1:
            return KeywordSearchResult(
                query=request.query,
                clarification_needed=True,
                message=(
                    f"“{query.article_label}”命中 {document_count} 份文件，无法确认你指的是哪一份。"
                    "请补充文件名、文号或标准号。"
                ),
                matches=matches,
            )
        return KeywordSearchResult(
            query=request.query,
            clarification_needed=False,
            message=f"已检索到 {len(matches)} 条可核验依据。以下内容仅为原文定位，不构成审批或法律结论。",
            matches=matches,
        )


def analyze_query(query: str) -> KeywordQuery:
    """Extract stable document and article clues without pretending to understand intent."""

    normalized = query.strip()
    reference_match = next((pattern.search(normalized) for pattern in _DOCUMENT_REFERENCE_PATTERNS if pattern.search(normalized)), None)
    article_match = _ARTICLE_PATTERN.search(normalized)
    document_reference = _normalise_reference(reference_match.group(0)) if reference_match else None
    article_label = _normalise_article(article_match.group(0)) if article_match else None
    remainder = normalized
    if reference_match:
        remainder = remainder.replace(reference_match.group(0), " ")
    if article_match:
        remainder = remainder.replace(article_match.group(0), " ")
    text_hint = _clean_text_hint(remainder)
    return KeywordQuery(
        raw_query=normalized,
        document_reference=document_reference,
        article_label=article_label,
        text_hint=text_hint,
    )


def city_scopes(city: str) -> tuple[str, ...]:
    """Include national rules when answering a city-level planning question."""

    normalized = city.strip()
    return ("全国",) if normalized == "全国" else (normalized, "全国")


def _normalise_reference(value: str) -> str:
    return re.sub(r"\s+", "", value).upper().replace("〔", "[").replace("〕", "]")


def _normalise_article(value: str) -> str:
    return re.sub(r"\s+", "", value)


def _clean_text_hint(value: str) -> str | None:
    cleaned = _SEPARATOR_PATTERN.sub(" ", value).strip()
    return cleaned if cleaned else None
