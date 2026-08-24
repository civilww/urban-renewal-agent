"""Integration tests for moving legal structure into generic parsed sections."""

from __future__ import annotations

import unittest

from urban_renewal_agent.domain.ingestion_models import ParsedSection
from urban_renewal_agent.infrastructure.structured_sections import structure_sections


class StructuredSectionsTests(unittest.TestCase):
    def test_legal_articles_keep_their_file_local_structure(self) -> None:
        sections = (
            ParsedSection(
                ordinal=1,
                text="第一章 总则\n第一条 第一条正文。\n第十条 第十条正文。",
            ),
        )

        result = structure_sections(sections)

        self.assertEqual([section.clause_label for section in result], ["第一条", "第十条"])
        self.assertEqual(result[1].location_label, "第一章 / 第十条")
        self.assertGreater(result[1].source_char_start, result[0].source_char_start)

    def test_ordinary_text_keeps_generic_section(self) -> None:
        original = ParsedSection(ordinal=1, text="普通政策说明。")

        result = structure_sections((original,))

        self.assertEqual(result, (original,))


if __name__ == "__main__":
    unittest.main()
