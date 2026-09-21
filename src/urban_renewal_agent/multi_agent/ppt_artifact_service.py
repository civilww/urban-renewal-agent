"""Independent A5 registration and integrity checks for worker-owned PPTX files."""

from __future__ import annotations

import hashlib
from pathlib import Path
from uuid import uuid4
from zipfile import BadZipFile, ZipFile

from urban_renewal_agent.multi_agent.ppt_artifact_store import PptArtifactStore
from urban_renewal_agent.multi_agent.ppt_artifacts import PptArtifactManifest, confined_pptx_path


class PptArtifactService:
    """Expose only registered, integrity-checked worker outputs for delivery."""

    def __init__(self, store: PptArtifactStore, artifact_root: Path) -> None:
        self._store = store
        self._artifact_root = artifact_root

    def prepare_manifest(
        self,
        *,
        report_mapping_id: str,
        draft_version: int,
        page_count: int,
        filename: str,
        artifact_id: str | None = None,
    ) -> PptArtifactManifest:
        """Construct metadata from one confined worker-owned output file."""

        provisional = PptArtifactManifest(
            artifact_id=artifact_id or str(uuid4()),
            report_mapping_id=report_mapping_id,
            draft_version=draft_version,
            filename=filename,
            sha256="0" * 64,
            page_count=page_count,
        )
        path = confined_pptx_path(self._artifact_root, provisional)
        if not path.is_file():
            raise ValueError("worker PPT artifact file is unavailable")
        return PptArtifactManifest(
            artifact_id=provisional.artifact_id,
            report_mapping_id=provisional.report_mapping_id,
            draft_version=provisional.draft_version,
            filename=provisional.filename,
            sha256=_sha256(path),
            page_count=provisional.page_count,
        )

        """Register one worker-owned file after its content and package checks pass."""

    def register(self, manifest: PptArtifactManifest) -> dict[str, object]:

        path = self._verified_path(manifest)
        self._store.save(manifest)
        result = manifest.public_dict()
        result["download_ready"] = True
        result["content_length"] = path.stat().st_size
        return result

    def read(self, artifact_id: str) -> tuple[PptArtifactManifest, Path]:
        """Resolve one registered artifact without accepting a caller-supplied path."""

        manifest = self._store.get(artifact_id)
        if manifest is None:
            raise LookupError(artifact_id)
        return manifest, self._verified_path(manifest)

    def _verified_path(self, manifest: PptArtifactManifest) -> Path:
        path = confined_pptx_path(self._artifact_root, manifest)
        if not path.is_file():
            raise ValueError("registered PPT artifact file is unavailable")
        if _sha256(path) != manifest.sha256:
            raise ValueError("registered PPT artifact failed its integrity check")
        _validate_pptx_package(path)
        return path


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _validate_pptx_package(path: Path) -> None:
    try:
        with ZipFile(path) as package:
            names = set(package.namelist())
    except BadZipFile as error:
        raise ValueError("registered artifact is not a valid PPTX package") from error
    required = {"[Content_Types].xml", "ppt/presentation.xml"}
    if not required.issubset(names):
        raise ValueError("registered artifact is not a valid PPTX package")
