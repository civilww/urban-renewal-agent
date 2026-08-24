"""Format-specific readers for local, user-provided files.

Readers only validate and extract text. They do not infer legal metadata.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from docx import Document as DocxDocument
from pptx import Presentation
from pypdf import PdfReader

from urban_renewal_agent.domain.ingestion_models import ParsedDocument, ParsedSection


class DocumentParseError(ValueError):
    """A known validation or extraction failure safe to report to the user."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class UnsupportedDocumentError(DocumentParseError):
    """Raised when a file extension is outside the supported P0 set."""


_MIME_TYPES = {
    ".txt": "text/plain",
    ".md": "text/markdown",
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
}


def supported_suffixes() -> tuple[str, ...]:
    """Return extensions accepted by the P0 pipeline."""

    return tuple(_MIME_TYPES)


def mime_type_for(path: Path) -> str:
    """Return the expected MIME type or fail before a parser is selected."""

    try:
        return _MIME_TYPES[path.suffix.lower()]
    except KeyError as error:
        supported = ", ".join(supported_suffixes())
        raise UnsupportedDocumentError(
            "unsupported_extension",
            f"Unsupported extension '{path.suffix}'. Supported extensions: {supported}.",
        ) from error


def parse_document(path: Path) -> ParsedDocument:
    """Validate and parse one supported source file."""

    suffix = path.suffix.lower()
    mime_type_for(path)
    if suffix in {".txt", ".md"}:
        return _parse_text(path)
    if suffix == ".pdf":
        return _parse_pdf(path)
    if suffix == ".docx":
        return _parse_docx(path)
    if suffix == ".pptx":
        return _parse_pptx(path)
    raise AssertionError("mime_type_for should reject unsupported extensions")


def _parse_text(path: Path) -> ParsedDocument:
    return _document_from_sections("plain_text", [_read_text_with_fallbacks(path)])


def _read_text_with_fallbacks(path: Path) -> str:
    raw = path.read_bytes()
    for encoding in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise DocumentParseError("unsupported_text_encoding", "Text is not UTF-8 or GB18030 encoded.")


def _parse_pdf(path: Path) -> ParsedDocument:
    if path.read_bytes()[:5] != b"%PDF-":
        raise DocumentParseError(
            "invalid_pdf_signature",
            "The .pdf file does not begin with the PDF signature; it may be an error page.",
        )
    try:
        reader = PdfReader(str(path))
        pages = [page.extract_text() or "" for page in reader.pages]
    except Exception as error:
        raise DocumentParseError("pdf_parse_failed", f"Unable to extract PDF text: {error}") from error
    return _document_from_sections("pypdf", pages, page_numbers=True)


def _parse_docx(path: Path) -> ParsedDocument:
    _validate_office_package(path, required_directory="word/")
    try:
        document = DocxDocument(str(path))
        lines = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
        lines.extend(_table_rows(document.tables))
    except Exception as error:
        raise DocumentParseError("docx_parse_failed", f"Unable to extract Word text: {error}") from error
    return _document_from_sections("python_docx", ["\n".join(lines)])


def _table_rows(tables: Iterable[object]) -> list[str]:
    rows: list[str] = []
    for table in tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            if any(cells):
                rows.append(" | ".join(cells))
    return rows


def _parse_pptx(path: Path) -> ParsedDocument:
    _validate_office_package(path, required_directory="ppt/")
    try:
        presentation = Presentation(str(path))
        slides: list[str] = []
        for slide in presentation.slides:
            values = [shape.text.strip() for shape in slide.shapes if hasattr(shape, "text")]
            slides.append("\n".join(value for value in values if value))
    except Exception as error:
        raise DocumentParseError("pptx_parse_failed", f"Unable to extract PowerPoint text: {error}") from error
    return _document_from_sections("python_pptx", slides, location_prefix="slide")


def _validate_office_package(path: Path, *, required_directory: str) -> None:
    try:
        with ZipFile(path) as package:
            names = package.namelist()
    except BadZipFile as error:
        raise DocumentParseError(
            "invalid_office_package",
            "The Office document is not a valid Open XML package.",
        ) from error
    if "[Content_Types].xml" not in names or not any(name.startswith(required_directory) for name in names):
        raise DocumentParseError(
            "invalid_office_package",
            "The Office document package does not match its filename extension.",
        )


def _document_from_sections(
    parser_name: str,
    values: list[str],
    *,
    page_numbers: bool = False,
    location_prefix: str = "section",
) -> ParsedDocument:
    sections = tuple(
        ParsedSection(
            ordinal=index,
            text=value.replace("\r\n", "\n").replace("\r", "\n").strip(),
            page_number=index if page_numbers else None,
            location_label=(f"{location_prefix} {index}" if location_prefix != "section" else None),
        )
        for index, value in enumerate(values, start=1)
        if value.strip()
    )
    if not sections:
        raise DocumentParseError(
            "no_extractable_text",
            "No extractable text was found; OCR is not enabled in the P0 pipeline.",
        )
    return ParsedDocument(parser_name=parser_name, sections=sections)
