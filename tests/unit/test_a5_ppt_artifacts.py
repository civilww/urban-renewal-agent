from pathlib import Path

import pytest

from urban_renewal_agent.multi_agent.ppt_artifacts import PptArtifactManifest, confined_pptx_path


def test_manifest_exposes_no_path_and_resolves_under_configured_root() -> None:
    manifest = PptArtifactManifest(
        artifact_id="00000000-0000-0000-0000-000000000001",
        report_mapping_id="00000000-0000-0000-0000-000000000002",
        draft_version=1,
        filename="report.pptx",
        sha256="a" * 64,
        page_count=6,
    )

    assert "path" not in manifest.public_dict()
    assert confined_pptx_path(Path("artifacts"), manifest).name == "report.pptx"


def test_manifest_rejects_client_path_traversal() -> None:
    with pytest.raises(ValueError, match="single PPTX"):
        PptArtifactManifest(
            artifact_id="00000000-0000-0000-0000-000000000001",
            report_mapping_id="00000000-0000-0000-0000-000000000002",
            draft_version=1,
            filename="../outside.pptx",
            sha256="a" * 64,
            page_count=6,
        )
