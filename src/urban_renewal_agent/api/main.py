"""FastAPI entry point with one reusable application runtime per service lifespan."""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from typing import cast

from fastapi import FastAPI, HTTPException, Query, Request

from urban_renewal_agent import __version__
from urban_renewal_agent.api.runtime import ApiRuntime, build_api_runtime
from urban_renewal_agent.domain.grounded_answer_models import GroundedAnswerRequest
from urban_renewal_agent.domain.hybrid_retrieval_models import HybridSearchRequest
from urban_renewal_agent.domain.keyword_retrieval_models import KeywordSearchRequest

RuntimeFactory = Callable[[], ApiRuntime]


def create_app(*, runtime_factory: RuntimeFactory = build_api_runtime) -> FastAPI:
    """Create the HTTP app and construct its dependency graph once per lifespan."""

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        application.state.runtime = runtime_factory()
        yield

    application = FastAPI(
        title="Urban Renewal Agent API",
        version=__version__,
        lifespan=lifespan,
    )

    @application.get("/health", tags=["system"])
    def health() -> dict[str, str]:
        """Return process health without connecting to external services."""

        return {"status": "ok", "version": __version__}

    @application.get("/search", tags=["retrieval"])
    def search(
        request: Request,
        query: str = Query(..., min_length=1, description="文件名、文号、标准号、条款号或关键词"),
        city: str = Query("上海市", min_length=1, description="项目城市；系统会同时检索全国依据"),
        limit: int = Query(5, ge=1, le=10, description="最多返回的依据卡片数"),
    ) -> dict[str, object]:
        """Return MySQL evidence cards without asking a model to generate a conclusion."""

        runtime = _runtime(request)
        if not runtime.settings.mysql.user or not runtime.settings.mysql.password:
            raise HTTPException(status_code=503, detail="MySQL credentials are not configured.")
        try:
            return runtime.keyword_retrieval_service.search(
                KeywordSearchRequest(query=query, city=city, limit=limit)
            ).to_dict()
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error

    @application.get("/hybrid-search", tags=["retrieval"])
    def hybrid_search(
        request: Request,
        query: str = Query(..., min_length=1, description="自然语言问题、文件线索、文号、标准号或条款号"),
        city: str = Query("上海市", min_length=1, description="项目城市；系统会同时检索全国依据"),
        limit: int = Query(5, ge=1, le=10, description="最多返回的依据卡片数"),
    ) -> dict[str, object]:
        """Return RRF-fused, MySQL-backed evidence with a safe keyword-only fallback."""

        runtime = _runtime(request)
        if not runtime.settings.mysql.user or not runtime.settings.mysql.password:
            raise HTTPException(status_code=503, detail="MySQL credentials are not configured.")
        try:
            return runtime.hybrid_retrieval_service.search(
                HybridSearchRequest(query=query, city=city, limit=limit)
            ).to_dict()
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error

    @application.get("/answer", tags=["answer"])
    def answer(
        request: Request,
        query: str = Query(..., min_length=1, description="需要依据支持的城市规划政策问题"),
        city: str = Query("上海市", min_length=1, description="项目城市；系统会同时检索全国依据"),
        limit: int = Query(5, ge=1, le=5, description="最多使用的依据卡片数量"),
    ) -> dict[str, object]:
        """Generate prose only from evidence and only after citation validation."""

        runtime = _runtime(request)
        if not runtime.settings.mysql.user or not runtime.settings.mysql.password:
            raise HTTPException(status_code=503, detail="MySQL credentials are not configured.")
        try:
            return runtime.grounded_answer_service.answer(
                GroundedAnswerRequest(query=query, city=city, limit=limit)
            ).to_dict()
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error

    return application


def _runtime(request: Request) -> ApiRuntime:
    """Retrieve the dependency graph created at application startup."""

    return cast(ApiRuntime, request.app.state.runtime)


app = create_app()