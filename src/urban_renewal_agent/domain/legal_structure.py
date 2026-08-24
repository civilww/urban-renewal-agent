"""Domain model for an explicitly labelled Chinese legal provision."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LegalClause:
    """One article and its body, with its document-local hierarchy retained."""

    ordinal: int
    text: str
    char_start: int
    char_end: int
    chapter_label: str | None
    section_label: str | None
    clause_label: str

    @property
    def location_label(self) -> str:
        """Produce a human-readable source location without inventing missing levels."""

        labels = (self.chapter_label, self.section_label, self.clause_label)
        return " / ".join(label for label in labels if label is not None)
