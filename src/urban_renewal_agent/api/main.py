"""Minimal API entry point for health and source-grounded policy retrieval."""

from fastapi import FastAPI, HTTPException, Query

from urban_renewal_agent import __version__
from urban_renewal_agent.application.grounded_answer import GroundedAnswerService
from urban_renewal_agent.application.hybrid_retrieval import HybridRetrievalService
from urban_renewal_agent.application.mysql_keyword_retrieval import MysqlKeywordRetrievalService
from urban_renewal_agent.application.semantic_retrieval import SemanticRetrievalService
from urban_renewal_agent.config import AppSettings
from urban_renewal_agent.domain.grounded_answer_models import GroundedAnswerRequest
from urban_renewal_agent.domain.hybrid_retrieval_models import HybridSearchRequest
from urban_renewal_agent.domain.keyword_retrieval_models import KeywordSearchRequest
from urban_renewal_agent.infrastructure.embeddings import BgeSmallZhEmbedder
from urban_renewal_agent.infrastructure.milvus_repository import MilvusVectorRepository
from urban_renewal_agent.infrastructure.mysql_keyword_repository import MysqlKeywordRepository
from urban_renewal_agent.infrastructure.openai_compatible_generator import (
    OpenAICompatibleAnswerGenerator,
    OpenAICompatibleSettings,
)

app = FastAPI(title="Urban Renewal Agent API", version=__version__)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    """Return process health without connecting to external services."""

    return {"status": "ok", "version": __version__}


@app.get("/search", tags=["retrieval"])
def search(
    query: str = Query(..., min_length=1, description="文件名、文号、标准号、条款号或关键词"),
    city: str = Query("上海市", min_length=1, description="项目城市；系统会同时检索全国依据"),
    limit: int = Query(5, ge=1, le=10, description="最多返回的依据卡片数"),
) -> dict[str, object]:
    """Return evidence cards from MySQL without asking a model to generate a conclusion."""

    settings = AppSettings.from_environment()
    if not settings.mysql.user or not settings.mysql.password:
        raise HTTPException(status_code=503, detail="MySQL credentials are not configured.")
    service = MysqlKeywordRetrievalService(MysqlKeywordRepository(settings.mysql))
    try:
        return service.search(KeywordSearchRequest(query=query, city=city, limit=limit)).to_dict()
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

@app.get("/hybrid-search", tags=["retrieval"])
def hybrid_search(
    query: str = Query(..., min_length=1, description="自然语言问题、文件线索、文号、标准号或条款号"),
    city: str = Query("上海市", min_length=1, description="项目城市；系统会同时检索全国依据"),
    limit: int = Query(5, ge=1, le=10, description="最多返回的依据卡片数"),
) -> dict[str, object]:
    """Return RRF-fused, MySQL-backed evidence while preserving keyword-only fallback."""

    settings = AppSettings.from_environment()
    if not settings.mysql.user or not settings.mysql.password:
        raise HTTPException(status_code=503, detail="MySQL credentials are not configured.")
    keyword_repository = MysqlKeywordRepository(settings.mysql)
    service = HybridRetrievalService(
        MysqlKeywordRetrievalService(keyword_repository),
        SemanticRetrievalService(BgeSmallZhEmbedder(), MilvusVectorRepository(settings.milvus)),
        keyword_repository,
    )
    try:
        return service.search(HybridSearchRequest(query=query, city=city, limit=limit)).to_dict()
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
@app.get("/answer", tags=["answer"])
def answer(
    query: str = Query(..., min_length=1, description="需要依据支持的城市规划政策问题"),
    city: str = Query("上海市", min_length=1, description="项目城市；系统会同时检索全国依据"),
    limit: int = Query(5, ge=1, le=5, description="最多使用的依据卡片数量"),
) -> dict[str, object]:
    """Generate prose only from hybrid evidence and expose it only after citation validation."""

    settings = AppSettings.from_environment()
    if not settings.mysql.user or not settings.mysql.password:
        raise HTTPException(status_code=503, detail="MySQL credentials are not configured.")
    keyword_repository = MysqlKeywordRepository(settings.mysql)
    hybrid_service = HybridRetrievalService(
        MysqlKeywordRetrievalService(keyword_repository),
        SemanticRetrievalService(BgeSmallZhEmbedder(), MilvusVectorRepository(settings.milvus)),
        keyword_repository,
    )
    service = GroundedAnswerService(
        hybrid_service,
        OpenAICompatibleAnswerGenerator(OpenAICompatibleSettings.from_environment()),
    )
    try:
        return service.answer(GroundedAnswerRequest(query=query, city=city, limit=limit)).to_dict()
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error