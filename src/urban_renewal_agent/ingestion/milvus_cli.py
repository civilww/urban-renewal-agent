"""Explicit command-line entry point for reviewing and running Milvus vector indexing."""

from __future__ import annotations

import argparse

from urban_renewal_agent.application.vector_indexing import (
    TextEmbedder,
    VectorIndexingService,
    VectorIndexRepository,
    build_vector_index_plan,
)
from urban_renewal_agent.config import AppSettings
from urban_renewal_agent.domain.vector_models import VectorIndexResult, VectorSourceChunk
from urban_renewal_agent.infrastructure.embeddings import BgeSmallZhEmbedder
from urban_renewal_agent.infrastructure.milvus_repository import MilvusVectorRepository
from urban_renewal_agent.infrastructure.mysql_vector_source_repository import (
    MysqlVectorSourceRepository,
)


def run_vector_indexing(
    chunks: list[VectorSourceChunk],
    *,
    dry_run: bool,
    embedder: TextEmbedder | None = None,
    repository: VectorIndexRepository | None = None,
) -> VectorIndexResult:
    """Preview the trusted index plan, or embed and write it when `dry_run` is false."""

    if dry_run:
        plan = build_vector_index_plan(chunks)
        return VectorIndexResult(plan=plan, indexed_count=0)
    if embedder is None or repository is None:
        raise ValueError("embedder and repository are required for a real vector indexing run")
    return VectorIndexingService(embedder, repository).index_chunks(chunks)


def main() -> None:
    """Load local settings, read the MySQL fact source, then print an auditable run summary."""

    parser = argparse.ArgumentParser(description="Index reviewed policy chunks into Milvus.")
    parser.add_argument("--dry-run", action="store_true", help="Show eligible chunks without embedding or writing.")
    args = parser.parse_args()
    settings = AppSettings.from_environment()
    if not settings.mysql.user or not settings.mysql.password:
        raise SystemExit("MYSQL_USER and MYSQL_PASSWORD must be configured in local .env.")
    chunks = MysqlVectorSourceRepository(settings.mysql).fetch_vector_source_chunks()
    result = run_vector_indexing(
        chunks,
        dry_run=args.dry_run,
        embedder=None if args.dry_run else BgeSmallZhEmbedder(),
        repository=None if args.dry_run else MilvusVectorRepository(settings.milvus),
    )
    print(
        {
            "dry_run": args.dry_run,
            "indexed_count": result.indexed_count,
            "plan": result.plan.summary,
            "excluded": [excluded.__dict__ for excluded in result.plan.excluded],
        }
    )


if __name__ == "__main__":
    main()
