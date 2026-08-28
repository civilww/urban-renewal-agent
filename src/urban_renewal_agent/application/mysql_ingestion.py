"""Build a validated MySQL write plan from approved local ingestion artifacts."""

from __future__ import annotations

import json
from collections import defaultdict
from collections.abc import Iterable
from datetime import date
from pathlib import Path
from typing import Any
from uuid import NAMESPACE_URL, uuid4, uuid5

from urban_renewal_agent.domain.mysql_ingestion_models import (
    MysqlChunkWrite,
    MysqlDocumentWrite,
    MysqlSectionWrite,
    MysqlWritePlan,
)


def load_approved_documents(manifest_path: Path) -> list[dict[str, Any]]:
    """Read only human-approved policy records from the metadata review manifest."""

    records = _read_jsonl(manifest_path)
    approved = [
        record
        for record in records
        if record.get("review_status") == "approved"
        and record.get("layer") == "policy_compliance"
    ]
    if not approved:
        raise ValueError("No approved policy_compliance records exist in the metadata manifest.")
    return approved


def build_write_plan(
    *,
    manifest_path: Path,
    documents_path: Path,
    chunks_path: Path,
) -> MysqlWritePlan:
    """Validate reviewed metadata and JSONL artifacts before any MySQL connection."""

    approved = load_approved_documents(manifest_path)
    parsed_documents = {_required(row, "id"): row for row in _read_jsonl(documents_path)}
    chunks_by_document: defaultdict[str, list[dict[str, Any]]] = defaultdict(list)
    for chunk in _read_jsonl(chunks_path):
        chunks_by_document[_required(chunk, "document_id")].append(chunk)

    writes = tuple(
        _build_document_write(
            metadata=metadata,
            parsed_document=parsed_documents.get(_required(metadata, "document_id")),
            chunks=chunks_by_document[_required(metadata, "document_id")],
        )
        for metadata in approved
    )
    return MysqlWritePlan(documents=writes)


def _build_document_write(
    *,
    metadata: dict[str, Any],
    parsed_document: dict[str, Any] | None,
    chunks: list[dict[str, Any]],
) -> MysqlDocumentWrite:
    document_id = _required(metadata, "document_id")
    if parsed_document is None:
        raise ValueError(f"Approved document {document_id} is missing from documents.jsonl.")
    if _required(parsed_document, "file_hash") != _required(metadata, "file_hash"):
        raise ValueError(f"File hash mismatch for approved document {document_id}.")
    if not chunks:
        raise ValueError(f"Approved document {document_id} has no extracted chunks.")
    for chunk in chunks:
        if _required(chunk, "document_file_hash") != _required(metadata, "file_hash"):
            raise ValueError(f"Chunk hash mismatch for approved document {document_id}.")

    version_id = _stable_id("version", f"{document_id}:{metadata['file_hash']}")
    sections = _build_sections(version_id=version_id, chunks=chunks)
    sections_by_ordinal = {section.ordinal: section.id for section in sections}
    chunk_writes = tuple(
        MysqlChunkWrite(
            id=_required(chunk, "id"),
            section_id=sections_by_ordinal[int(chunk["section_ordinal"])],
            ordinal=int(chunk["chunk_ordinal"]),
            content=_required(chunk, "content"),
            char_start=int(chunk["char_start"]),
            char_end=int(chunk["char_end"]),
        )
        for chunk in sorted(chunks, key=lambda item: int(item["chunk_ordinal"]))
    )
    return MysqlDocumentWrite(
        ingestion_run_id=str(uuid4()),
        document_id=document_id,
        title=_required(metadata, "title"),
        document_type=_required(metadata, "document_type"),
        city=_city_for_jurisdiction(_required(metadata, "jurisdiction")),
        issuer=_optional_text(metadata.get("issuer")),
        document_number=_optional_text(metadata.get("document_number")),
        source_url=_required(metadata, "official_source_url"),
        status=_required(metadata, "document_status"),
        review_status=_required(metadata, "review_status"),
        evidence_layer=_required(metadata, "layer"),
        last_verified_at=_optional_date(metadata.get("reviewed_at")),
        version_id=version_id,
        file_name=_required(parsed_document, "file_name"),
        file_hash=_required(metadata, "file_hash"),
        mime_type=_required(parsed_document, "mime_type"),
        published_at=_optional_date(metadata.get("published_at")),
        last_amended_at=_optional_date(metadata.get("last_amended_at")),
        effective_from=_optional_date(metadata.get("effective_from")),
        effective_to=_optional_date(metadata.get("effective_to")),
        parser_name=_required(parsed_document, "parser_name"),
        sections=sections,
        chunks=chunk_writes,
    )


def _build_sections(*, version_id: str, chunks: Iterable[dict[str, Any]]) -> tuple[MysqlSectionWrite, ...]:
    """Deduplicate chunk-local information into one stable row per source section."""

    representatives: dict[int, dict[str, Any]] = {}
    for chunk in chunks:
        ordinal = int(chunk["section_ordinal"])
        representatives.setdefault(ordinal, chunk)
    return tuple(
        MysqlSectionWrite(
            id=_stable_id("section", f"{version_id}:{ordinal}"),
            ordinal=ordinal,
            heading=_heading_for(chunk),
            page_number=_optional_int(chunk.get("page_number")),
            clause_label=_optional_text(chunk.get("clause_label")),
        )
        for ordinal, chunk in sorted(representatives.items())
    )


def _heading_for(chunk: dict[str, Any]) -> str | None:
    labels = [
        _optional_text(chunk.get("chapter_label")),
        _optional_text(chunk.get("section_label")),
    ]
    heading = " / ".join(label for label in labels if label is not None)
    return heading or _optional_text(chunk.get("location_label"))


def _city_for_jurisdiction(jurisdiction: str) -> str:
    """Map reviewed scope into the current MySQL schema's single city field."""

    if jurisdiction == "national":
        return "全国"
    if jurisdiction in {"上海", "上海市"}:
        return "上海市"
    raise ValueError(f"Unsupported approved jurisdiction for MySQL ingestion: {jurisdiction}")


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        raise ValueError(f"Required JSONL file does not exist: {path}")
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _stable_id(kind: str, value: str) -> str:
    return str(uuid5(NAMESPACE_URL, f"urban-renewal-agent:{kind}:{value}"))


def _required(record: dict[str, Any], field: str) -> str:
    value = record.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Required field '{field}' is missing or empty.")
    return value


def _optional_text(value: Any) -> str | None:
    return value.strip() if isinstance(value, str) and value.strip() else None


def _optional_date(value: Any) -> date | None:
    text = _optional_text(value)
    return date.fromisoformat(text) if text is not None else None


def _optional_int(value: Any) -> int | None:
    return int(value) if value is not None else None
