"""Conservative structure extraction for Chinese regulations and standards.

The parser only trusts explicit line-start headings. If it cannot find an
article, it returns no structure so the caller can use generic chunking.
"""

from __future__ import annotations

import re

from urban_renewal_agent.domain.legal_structure import LegalClause

_NUMBER = r"[一二三四五六七八九十百千万零〇0-9]+"
_CHAPTER = re.compile(rf"^\s*(?P<label>第\s*{_NUMBER}\s*章)")
_SECTION = re.compile(rf"^\s*(?P<label>第\s*{_NUMBER}\s*节)")
_ARTICLE = re.compile(rf"^\s*(?P<label>第\s*{_NUMBER}\s*条)")


def extract_legal_clauses(text: str) -> tuple[LegalClause, ...]:
    """Extract article-sized sections, or return an empty tuple when unsupported.

    A chapter heading closes the preceding article so a new chapter title never
    becomes evidence for the final article of the preceding chapter.
    """

    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    chapter_label: str | None = None
    section_label: str | None = None
    open_clause: _OpenClause | None = None
    clauses: list[LegalClause] = []
    offset = 0

    for line in normalized.splitlines(keepends=True):
        line_end = offset + len(line)
        chapter_match = _CHAPTER.match(line)
        section_match = _SECTION.match(line)
        article_match = _ARTICLE.match(line)

        if chapter_match:
            _close_clause(open_clause, offset, normalized, clauses)
            open_clause = None
            chapter_label = _normalise_label(chapter_match.group("label"))
            section_label = None
        elif section_match:
            _close_clause(open_clause, offset, normalized, clauses)
            open_clause = None
            section_label = _normalise_label(section_match.group("label"))
        elif article_match:
            _close_clause(open_clause, offset, normalized, clauses)
            open_clause = _OpenClause(
                start=offset,
                chapter_label=chapter_label,
                section_label=section_label,
                clause_label=_normalise_label(article_match.group("label")),
            )
        offset = line_end

    _close_clause(open_clause, len(normalized), normalized, clauses)
    return tuple(clauses)


class _OpenClause:
    """Mutable parser state kept private to this infrastructure module."""

    def __init__(
        self,
        *,
        start: int,
        chapter_label: str | None,
        section_label: str | None,
        clause_label: str,
    ) -> None:
        self.start = start
        self.chapter_label = chapter_label
        self.section_label = section_label
        self.clause_label = clause_label


def _close_clause(
    open_clause: _OpenClause | None,
    end: int,
    document_text: str,
    clauses: list[LegalClause],
) -> None:
    if open_clause is None:
        return
    raw_text = document_text[open_clause.start:end]
    text = raw_text.strip()
    if not text:
        return
    leading_whitespace = len(raw_text) - len(raw_text.lstrip())
    trailing_whitespace = len(raw_text) - len(raw_text.rstrip())
    clauses.append(
        LegalClause(
            ordinal=len(clauses) + 1,
            text=text,
            char_start=open_clause.start + leading_whitespace,
            char_end=end - trailing_whitespace,
            chapter_label=open_clause.chapter_label,
            section_label=open_clause.section_label,
            clause_label=open_clause.clause_label,
        )
    )


def _normalise_label(label: str) -> str:
    return re.sub(r"\s+", "", label)
