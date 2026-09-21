import tempfile
from pathlib import Path

import pytest

from urban_renewal_agent.multi_agent.ppt_artifact_store import PptArtifactStore
from urban_renewal_agent.multi_agent.ppt_artifacts import PptArtifactManifest


def test_store_keeps_manifest_immutable() -> None:
    manifest = PptArtifactManifest(
        artifact_id="00000000-0000-0000-0000-000000000003",
        report_mapping_id="00000000-0000-0000-0000-000000000004",
        draft_version=1,
        filename="report.pptx",
        sha256="b" * 64,
        page_count=6,
    )
    with tempfile.TemporaryDirectory() as directory:
        store = PptArtifactStore(Path(directory) / "artifacts.sqlite3")
        store.save(manifest)
        assert store.get(manifest.artifact_id) == manifest
        with pytest.raises(ValueError, match="cannot be overwritten"):
            store.save(manifest)
