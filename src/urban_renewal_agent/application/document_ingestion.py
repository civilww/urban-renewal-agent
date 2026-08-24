"""Use case for turning local source files into reviewable JSONL-ready records."""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from urban_renewal_agent.domain.ingestion_models import (
    ChunkRecord,
    DocumentLayer,
    DocumentRecord,
    IngestionResult,
    IngestionStatus,
    ParsedSection,
)
from urban_renewal_agent.infrastructure.document_parsers import (
    DocumentParseError,
    mime_type_for,
    parse_document,
    supported_suffixes,
)
from urban_renewal_agent.infrastructure.structured_sections import structure_sections


@dataclass(frozen=True)
class IngestionOptions:
    """Tunable, explicit settings for one ingestion run."""

    chunk_size: int = 1000
    chunk_overlap: int = 150
    include_research: bool = False

    def __post_init__(self) -> None:
        if self.chunk_size < 100:
            raise ValueError("chunk_size must be at least 100 characters")
        if not 0 <= self.chunk_overlap < self.chunk_size:
            raise ValueError("chunk_overlap must be at least 0 and smaller than chunk_size")


class DocumentIngestionService:
    """Coordinate discovery, validation, parsing, classification and chunking."""

    def ingest(self, *, input_dir: Path, options: IngestionOptions) -> IngestionResult:
        if not input_dir.is_dir():
            raise ValueError(f"Input directory does not exist: {input_dir}")

        document_records: list[DocumentRecord] = []
        chunk_records: list[ChunkRecord] = []
        for source_path in _discover_files(input_dir):
            record, chunks = self._ingest_one(
                source_path=source_path,
                input_dir=input_dir,
                options=options,
            )
            document_records.append(record)
            chunk_records.extend(chunks)

        return IngestionResult(documents=tuple(document_records), chunks=tuple(chunk_records))

    def _ingest_one(
        self,
        *,
        source_path: Path,
        input_dir: Path,
        options: IngestionOptions,
    ) -> tuple[DocumentRecord, list[ChunkRecord]]:
        relative_path = source_path.relative_to(input_dir).as_posix()
        file_hash = _file_hash(source_path)
        document_id = _stable_id("document", file_hash)
        layer = _classify_layer(source_path.stem)
        eligible = layer is DocumentLayer.POLICY_COMPLIANCE
        base = {
            "id": document_id,
            "source_path": relative_path,
            "file_name": source_path.name,
            "title_suggestion": source_path.stem,
            "file_hash": file_hash,
            "document_type_suggestion": _classify_document_type(source_path.stem),
            "layer": layer,
            "eligible_for_policy_retrieval": eligible,
        }

        try:
            mime_type = mime_type_for(source_path)
            parsed = parse_document(source_path)
            parsed_sections = structure_sections(parsed.sections)
        except DocumentParseError as error:
            return (
                DocumentRecord(
                    **base,
                    mime_type=_safe_mime_type(source_path),
                    parser_name=None,
                    status=IngestionStatus.REJECTED,
                    error_code=error.code,
                    error_message=str(error),
                ),
                [],
            )

        if layer is DocumentLayer.RESEARCH_STRATEGY and not options.include_research:
            return (
                DocumentRecord(
                    **base,
                    mime_type=mime_type,
                    parser_name=parsed.parser_name,
                    status=IngestionStatus.SKIPPED,
                    error_code="research_excluded",
                    error_message="Research sources require --include-research for this run.",
                ),
                [],
            )

        chunks = _make_chunks(
            document_id=document_id,
            file_hash=file_hash,
            source_path=relative_path,
            sections=parsed_sections,
            layer=layer,
            eligible=eligible,
            chunk_size=options.chunk_size,
            chunk_overlap=options.chunk_overlap,
        )
        return (
            DocumentRecord(
                **base,
                mime_type=mime_type,
                parser_name=parsed.parser_name,
                status=IngestionStatus.PROCESSED,
            ),
            chunks,
        )


def _discover_files(input_dir: Path) -> list[Path]:
    """Return supported-looking files in a stable path order, including invalid PDFs."""

    return sorted(
        (path for path in input_dir.rglob("*") if path.is_file() and path.suffix.lower() in supported_suffixes()),
        key=lambda path: path.as_posix().lower(),
    )


def _file_hash(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _stable_id(kind: str, value: str) -> str:
    return str(uuid5(NAMESPACE_URL, f"urban-renewal-agent:{kind}:{value}"))


def _safe_mime_type(path: Path) -> str:
    try:
        return mime_type_for(path)
    except DocumentParseError:
        return "application/octet-stream"


def _classify_layer(title: str) -> DocumentLayer:
    research_hints = ("workshop", "community", "15-minute", "15 minute", "post-industrial", "reinvention")
    normalized = title.casefold()
    if any(hint in normalized for hint in research_hints):
        return DocumentLayer.RESEARCH_STRATEGY
    return DocumentLayer.POLICY_COMPLIANCE


def _classify_document_type(title: str) -> str:
    if _classify_layer(title) is DocumentLayer.RESEARCH_STRATEGY:
        return "research_paper"
    if "法" in title and "办法" not in title and "标准" not in title:
        return "law"
    if "办法" in title:
        return "administrative_rule"
    if "标准" in title or "规范" in title:
        return "technical_standard"
    if "指南" in title or "指引" in title:
        return "planning_guide"
    return "unclassified"


def _make_chunks(
    *,
    document_id: str,
    file_hash: str,
    source_path: str,
    sections: tuple[ParsedSection, ...],
    layer: DocumentLayer,
    eligible: bool,
    chunk_size: int,
    chunk_overlap: int,
) -> list[ChunkRecord]:
    records: list[ChunkRecord] = []
    next_ordinal = 1
    for section in sections:
        for start, end, content in split_text(section.text, chunk_size=chunk_size, overlap=chunk_overlap):
            location = section.location_label or _text_location(section, start, end)
            records.append(
                ChunkRecord(
                    id=_stable_id("chunk", f"{file_hash}:{section.ordinal}:{start}:{end}"),
                    document_id=document_id,
                    document_file_hash=file_hash,
                    source_path=source_path,
                    section_ordinal=section.ordinal,
                    chunk_ordinal=next_ordinal,
                    content=content,
                    char_start=section.source_char_start + start,
                    char_end=section.source_char_start + end,
                    page_number=section.page_number,
                    location_label=location,
                    layer=layer,
                    eligible_for_policy_retrieval=eligible,
                    chapter_label=section.chapter_label,
                    section_label=section.section_label,
                    clause_label=section.clause_label,
                )
            )
            next_ordinal += 1
    return records


def _text_location(section: ParsedSection, start: int, end: int) -> str:
    if section.page_number is not None:
        return f"page {section.page_number}, characters {start}-{end}"
    return f"section {section.ordinal}, characters {start}-{end}"


def split_text(text: str, *, chunk_size: int, overlap: int) -> list[tuple[int, int, str]]:
    """Split text predictably, favouring nearby paragraph/sentence boundaries."""

    normalized = text.strip()
    if not normalized:
        return []

    chunks: list[tuple[int, int, str]] = []
    start = 0
    text_length = len(normalized)
    while start < text_length:
        limit = min(start + chunk_size, text_length)
        end = limit if limit == text_length else _preferred_break(normalized, start, limit)
        if end <= start:
            end = limit
        raw_chunk = normalized[start:end]
        content = raw_chunk.strip()
        if content:
            left_trim = len(raw_chunk) - len(raw_chunk.lstrip())
            right_trim = len(raw_chunk) - len(raw_chunk.rstrip())
            chunks.append((start + left_trim, end - right_trim, content))
        if end == text_length:
            break
        start = max(end - overlap, start + 1)
    return chunks


def _preferred_break(text: str, start: int, limit: int) -> int:
    """Select the latest readable boundary in the latter half of a span."""

    minimum = start + max(1, (limit - start) // 2)
    boundaries = "\n。！？；.!?;"
    for index in range(limit - 1, minimum - 1, -1):
        if text[index] in boundaries:
            return index + 1
    return limit
