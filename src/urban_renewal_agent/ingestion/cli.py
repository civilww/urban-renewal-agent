"""CLI for producing JSONL ingestion drafts without touching external stores."""

from __future__ import annotations

import argparse
from pathlib import Path

from urban_renewal_agent.application.document_ingestion import (
    DocumentIngestionService,
    IngestionOptions,
)
from urban_renewal_agent.infrastructure.ingestion_output import write_ingestion_result


def build_parser() -> argparse.ArgumentParser:
    """Build the explicit command contract used in Spec 0003."""

    parser = argparse.ArgumentParser(description="Create reviewable local document ingestion artifacts.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    ingest = subparsers.add_parser("ingest", help="parse and chunk a local source directory")
    ingest.add_argument("--input-dir", type=Path, default=Path("data/raw/private-or-user"))
    ingest.add_argument("--output-dir", type=Path, default=Path("data/processed"))
    ingest.add_argument("--chunk-size", type=int, default=1000)
    ingest.add_argument("--chunk-overlap", type=int, default=150)
    ingest.add_argument(
        "--include-research",
        action="store_true",
        help="also parse research; it remains excluded from policy-compliance retrieval",
    )
    return parser


def main() -> int:
    """Run the selected command and print an auditable one-line summary."""

    args = build_parser().parse_args()
    if args.command != "ingest":
        raise AssertionError("argparse should only permit known commands")
    options = IngestionOptions(
        chunk_size=args.chunk_size,
        chunk_overlap=args.chunk_overlap,
        include_research=args.include_research,
    )
    result = DocumentIngestionService().ingest(input_dir=args.input_dir, options=options)
    output_dir = write_ingestion_result(result=result, output_root=args.output_dir)
    summary = result.summary
    print(
        f"Ingestion draft written to {output_dir} | "
        f"processed={summary['processed']} rejected={summary['rejected']} "
        f"skipped={summary['skipped']} chunks={summary['chunks']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
