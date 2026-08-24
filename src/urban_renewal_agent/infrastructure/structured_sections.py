"""Adapter that applies legal structure extraction to generic parsed sections."""

from __future__ import annotations

from urban_renewal_agent.domain.ingestion_models import ParsedSection
from urban_renewal_agent.infrastructure.legal_structure import extract_legal_clauses


def structure_sections(sections: tuple[ParsedSection, ...]) -> tuple[ParsedSection, ...]:
    """Split only explicitly labelled legal text; preserve other source sections.

    The result uses one monotonically increasing ordinal so downstream chunk IDs
    remain unique within one source document.
    """

    structured: list[ParsedSection] = []
    next_ordinal = 1
    for source_section in sections:
        clauses = extract_legal_clauses(source_section.text)
        if not clauses:
            structured.append(
                ParsedSection(
                    ordinal=next_ordinal,
                    text=source_section.text,
                    page_number=source_section.page_number,
                    location_label=source_section.location_label,
                    source_char_start=source_section.source_char_start,
                )
            )
            next_ordinal += 1
            continue

        for clause in clauses:
            structured.append(
                ParsedSection(
                    ordinal=next_ordinal,
                    text=clause.text,
                    page_number=source_section.page_number,
                    location_label=clause.location_label,
                    source_char_start=source_section.source_char_start + clause.char_start,
                    chapter_label=clause.chapter_label,
                    section_label=clause.section_label,
                    clause_label=clause.clause_label,
                )
            )
            next_ordinal += 1
    return tuple(structured)
