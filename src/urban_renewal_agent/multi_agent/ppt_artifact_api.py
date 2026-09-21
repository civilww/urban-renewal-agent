"""Authenticated, read-only HTTP boundary for A5 PPTX delivery."""

from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse

from urban_renewal_agent import __version__
from urban_renewal_agent.multi_agent.ppt_artifact_service import PptArtifactService
from urban_renewal_agent.multi_agent.ppt_artifact_store import PptArtifactStore

PptArtifactServiceFactory = Callable[[], PptArtifactService]


def create_ppt_artifact_app(
    *,
    service_factory: PptArtifactServiceFactory | None = None,
    shared_token: str | None = None,
) -> FastAPI:
    """Create a file-only service that never exposes filesystem paths."""

    token = _required_token(shared_token)
    application = FastAPI(title="Urban Renewal A5 PPT Artifact Worker", version=__version__)
    application.state.ppt_artifact_service = (service_factory or _build_default_service)()

    @application.middleware("http")
    async def local_delivery_auth(request: Request, call_next: Callable[..., object]) -> object:
        if request.url.path == "/health":
            return await call_next(request)
        if request.headers.get("Authorization") != f"Bearer {token}":
            return JSONResponse(status_code=401, content={"detail": "A5 bearer token required"})
        return await call_next(request)

    @application.get("/health", tags=["system"])
    def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    @application.get("/artifacts/{artifact_id}", tags=["A5: delivery"])
    def download(artifact_id: str, request: Request) -> FileResponse:
        try:
            manifest, path = _service(request, service_factory).read(artifact_id)
        except LookupError as error:
            raise HTTPException(status_code=404, detail="PPT artifact not found") from error
        except ValueError as error:
            raise HTTPException(status_code=409, detail="PPT artifact is not available") from error
        return FileResponse(
            path,
            media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
            filename=manifest.filename,
            headers={"ETag": f'"{manifest.sha256}"'},
        )

    return application


def _service(request: Request, factory: PptArtifactServiceFactory | None) -> PptArtifactService:
    if not hasattr(request.app.state, "ppt_artifact_service"):
        request.app.state.ppt_artifact_service = (factory or _build_default_service)()
    return request.app.state.ppt_artifact_service


def _build_default_service() -> PptArtifactService:
    database = Path(os.environ.get("A5_PPT_ARTIFACT_DB", "data/local/a5_ppt_artifacts.sqlite3"))
    root = Path(os.environ.get("A5_PPT_ARTIFACT_ROOT", "artifacts/a5"))
    return PptArtifactService(PptArtifactStore(database), root)


def _required_token(value: str | None) -> str:
    token = value if value is not None else os.environ.get("CITYAGENT_A2A_SHARED_TOKEN")
    if not token or not token.strip():
        raise RuntimeError("CITYAGENT_A2A_SHARED_TOKEN must be configured")
    return token.strip()
