"""CLI for planning or writing approved policy artifacts to MySQL."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from urban_renewal_agent.application.mysql_ingestion import build_write_plan
from urban_renewal_agent.config import AppSettings
from urban_renewal_agent.infrastructure.mysql_ingestion_repository import MysqlIngestionRepository


def build_parser() -> argparse.ArgumentParser:
    """Describe the safe dry-run and explicit write commands."""

    parser = argparse.ArgumentParser(description="Write approved policy documents to MySQL.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    for command in ("plan", "write"):
        child = subparsers.add_parser(command)
        child.add_argument(
            "--manifest",
            type=Path,
            default=Path("data/manifests/user-corpus-metadata-review.jsonl"),
        )
        child.add_argument(
            "--documents",
            type=Path,
            default=Path("data/processed/20260817T034433Z/documents.jsonl"),
        )
        child.add_argument(
            "--chunks",
            type=Path,
            default=Path("data/processed/20260817T034433Z/chunks.jsonl"),
        )
        if command == "write":
            child.add_argument("--confirm-write", action="store_true")
    return parser


def main() -> int:
    """Build a plan, then write only after an explicit command-line confirmation."""

    args = build_parser().parse_args()
    plan = build_write_plan(
        manifest_path=args.manifest,
        documents_path=args.documents,
        chunks_path=args.chunks,
    )
    if args.command == "plan":
        print(json.dumps(plan.summary, ensure_ascii=False, sort_keys=True))
        return 0
    if not args.confirm_write:
        raise SystemExit("Refusing to write without --confirm-write. Use the 'plan' command to preview.")

    settings = AppSettings.from_environment()
    if not settings.mysql.user or not settings.mysql.password:
        raise SystemExit("MYSQL_USER and MYSQL_PASSWORD must be configured before writing.")
    written = MysqlIngestionRepository(settings.mysql).write_plan(plan)
    print(f"MySQL ingestion completed for {written} approved documents.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
