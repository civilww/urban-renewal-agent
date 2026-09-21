"""A5 immutable PPTX artifact metadata and path confinement."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from uuid import UUID


@dataclass(frozen=True)
class PptArtifactManifest:
    """Metadata returned to callers without exposing a server filesystem path."""

    artifact_id: str
    report_mapping_id: str
    draft_version: int
    filename: str
    sha256: str
    page_count: int

    def __post_init__(self) -> None:
        UUID(self.artifact_id)
        UUID(self.report_mapping_id)
        if self.draft_version < 1 or not 6 <= self.page_count <= 8:
            raise ValueError("invalid PPT artifact version or page count")
        if not self.filename.endswith(".pptx") or Path(self.filename).name != self.filename:
            raise ValueError("artifact filename must be a single PPTX filename")
        if len(self.sha256) != 64 or any(char not in "0123456789abcdef" for char in self.sha256):
            raise ValueError("artifact sha256 must be lowercase hex")

    def public_dict(self) -> dict[str, object]:
        return {
            "artifact_id": self.artifact_id,
            "report_mapping_id": self.report_mapping_id,
            "draft_version": self.draft_version,
            "filename": self.filename,
            "sha256": self.sha256,
            "page_count": self.page_count,
        }


def confined_pptx_path(root: Path, manifest: PptArtifactManifest) -> Path:
    """Resolve a server-side path only from validated, server-owned metadata."""

    base = root.resolve()
    candidate = (base / manifest.filename).resolve()
    if candidate.parent != base:
        raise ValueError("artifact path escaped the configured root")
    return candidate
