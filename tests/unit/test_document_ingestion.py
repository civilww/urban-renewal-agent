"""Tests for deterministic, safe local document ingestion."""

from __future__ import annotations

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from urban_renewal_agent.application.document_ingestion import (
    DocumentIngestionService,
    IngestionOptions,
    split_text,
)
from urban_renewal_agent.domain.ingestion_models import DocumentLayer, IngestionStatus


class DocumentIngestionTests(unittest.TestCase):
    def test_text_file_generates_stable_document_and_chunks(self) -> None:
        with TemporaryDirectory() as directory:
            input_dir = Path(directory)
            (input_dir / "中华人民共和国城乡规划法.txt").write_text("第一条。" * 120, encoding="utf-8")
            options = IngestionOptions(chunk_size=120, chunk_overlap=20)
            first = DocumentIngestionService().ingest(input_dir=input_dir, options=options)
            second = DocumentIngestionService().ingest(input_dir=input_dir, options=options)

        self.assertEqual(first.documents[0].status, IngestionStatus.PROCESSED)
        self.assertEqual(first.documents[0].document_type_suggestion, "law")
        self.assertEqual(first.documents[0].id, second.documents[0].id)
        self.assertEqual([chunk.id for chunk in first.chunks], [chunk.id for chunk in second.chunks])
        self.assertTrue(first.chunks)

    def test_html_error_saved_as_pdf_is_rejected(self) -> None:
        with TemporaryDirectory() as directory:
            input_dir = Path(directory)
            (input_dir / "broken.pdf").write_text("<!DOCTYPE html><title>Error</title>", encoding="utf-8")
            result = DocumentIngestionService().ingest(
                input_dir=input_dir,
                options=IngestionOptions(),
            )

        self.assertEqual(result.documents[0].status, IngestionStatus.REJECTED)
        self.assertEqual(result.documents[0].error_code, "invalid_pdf_signature")
        self.assertEqual(result.chunks, ())

    def test_research_is_separated_from_policy_retrieval(self) -> None:
        with TemporaryDirectory() as directory:
            input_dir = Path(directory)
            (input_dir / "15-Minute-City.txt").write_text("strategy " * 100, encoding="utf-8")
            excluded = DocumentIngestionService().ingest(
                input_dir=input_dir,
                options=IngestionOptions(),
            )
            included = DocumentIngestionService().ingest(
                input_dir=input_dir,
                options=IngestionOptions(include_research=True),
            )

        self.assertEqual(excluded.documents[0].status, IngestionStatus.SKIPPED)
        self.assertEqual(included.documents[0].status, IngestionStatus.PROCESSED)
        self.assertEqual(included.documents[0].layer, DocumentLayer.RESEARCH_STRATEGY)
        self.assertFalse(included.chunks[0].eligible_for_policy_retrieval)

    def test_chunking_prefers_boundaries_and_respects_overlap(self) -> None:
        text = "甲。乙。丙。丁。戊。己。庚。辛。壬。癸。"
        chunks = split_text(text, chunk_size=10, overlap=2)

        self.assertGreater(len(chunks), 1)
        self.assertEqual(chunks[0][2][-1], "。")
        self.assertLess(chunks[1][0], chunks[0][1])


if __name__ == "__main__":
    unittest.main()
