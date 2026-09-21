from __future__ import annotations

import hashlib
import tempfile
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from fastapi.testclient import TestClient

from urban_renewal_agent.multi_agent.ppt_artifact_api import create_ppt_artifact_app
from urban_renewal_agent.multi_agent.ppt_artifact_service import PptArtifactService
from urban_renewal_agent.multi_agent.ppt_artifact_store import PptArtifactStore
from urban_renewal_agent.multi_agent.ppt_artifacts import PptArtifactManifest


def test_registered_worker_output_is_downloaded_only_after_integrity_check() -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory) / "outputs"
        root.mkdir()
        content = _pptx_bytes()
        output = root / "report.pptx"
        output.write_bytes(content)
        manifest = _manifest(content)
        service = PptArtifactService(PptArtifactStore(Path(directory) / "artifacts.sqlite3"), root)
        manifest = service.prepare_manifest(
            report_mapping_id="00000000-0000-0000-0000-000000000006",
            draft_version=1,
            page_count=6,
            filename="report.pptx",
            artifact_id="00000000-0000-0000-0000-000000000005",
        )

        public = service.register(manifest)
        app = create_ppt_artifact_app(service_factory=lambda: service, shared_token="token")

        assert "path" not in public
        with TestClient(app) as client:
            unauthorized = client.get(f"/artifacts/{manifest.artifact_id}")
            response = client.get(
                f"/artifacts/{manifest.artifact_id}", headers={"Authorization": "Bearer token"}
            )
            output.write_bytes(_pptx_bytes(extra="changed"))
            changed = client.get(
                f"/artifacts/{manifest.artifact_id}", headers={"Authorization": "Bearer token"}
            )

    assert unauthorized.status_code == 401
    assert response.status_code == 200
    assert response.content == content
    assert response.headers["etag"] == f'"{manifest.sha256}"'
    assert changed.status_code == 409


def test_registration_rejects_non_pptx_worker_output() -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory) / "outputs"
        root.mkdir()
        content = b"not a presentation"
        (root / "report.pptx").write_bytes(content)
        service = PptArtifactService(PptArtifactStore(Path(directory) / "artifacts.sqlite3"), root)

        try:
            service.register(_manifest(content))
        except ValueError as error:
            assert "valid PPTX" in str(error)
        else:
            raise AssertionError("invalid PPTX output was registered")


def _manifest(content: bytes) -> PptArtifactManifest:
    return PptArtifactManifest(
        artifact_id="00000000-0000-0000-0000-000000000005",
        report_mapping_id="00000000-0000-0000-0000-000000000006",
        draft_version=1,
        filename="report.pptx",
        sha256=hashlib.sha256(content).hexdigest(),
        page_count=6,
    )


def _pptx_bytes(*, extra: str = "") -> bytes:
    output = BytesIO()
    with ZipFile(output, "w") as package:
        package.writestr("[Content_Types].xml", "<Types />")
        package.writestr("ppt/presentation.xml", f"<presentation>{extra}</presentation>")
    return output.getvalue()
