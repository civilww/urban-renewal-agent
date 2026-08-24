"""Tests for conservative Chinese legal article extraction."""

from __future__ import annotations

import unittest

from urban_renewal_agent.infrastructure.legal_structure import extract_legal_clauses


class LegalStructureTests(unittest.TestCase):
    def test_extracts_indented_chapter_and_articles(self) -> None:
        text = """  第一章 总则
  第一条 第一条正文。
  第二条 第二条正文。
"""

        clauses = extract_legal_clauses(text)

        self.assertEqual([clause.clause_label for clause in clauses], ["第一条", "第二条"])
        self.assertEqual(clauses[0].chapter_label, "第一章")
        self.assertEqual(clauses[0].location_label, "第一章 / 第一条")
        self.assertIn("第一条正文", clauses[0].text)

    def test_keeps_same_article_label_separate_per_document_input(self) -> None:
        planning = extract_legal_clauses("第一条 规划法第十条前。\n第十条 规划法正文。")
        land = extract_legal_clauses("第一条 土地法第十条前。\n第十条 土地法正文。")

        self.assertEqual(planning[-1].clause_label, land[-1].clause_label)
        self.assertNotEqual(planning[-1].text, land[-1].text)

    def test_returns_empty_when_text_has_no_explicit_articles(self) -> None:
        self.assertEqual(extract_legal_clauses("这是一份普通政策说明。"), ())

    def test_chapter_heading_does_not_belong_to_previous_article(self) -> None:
        text = "第一章 总则\n第一条 第一章内容。\n第二章 实施\n第二条 第二章内容。"

        clauses = extract_legal_clauses(text)

        self.assertEqual(len(clauses), 2)
        self.assertNotIn("第二章", clauses[0].text)
        self.assertEqual(clauses[1].chapter_label, "第二章")


if __name__ == "__main__":
    unittest.main()
