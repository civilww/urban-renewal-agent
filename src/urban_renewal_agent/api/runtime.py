"""Application-lifetime composition of retrieval and answer services."""

from __future__ import annotations

from dataclasses import dataclass

from urban_renewal_agent.application.grounded_answer import GroundedAnswerService
from urban_renewal_agent.application.hybrid_retrieval import HybridRetrievalService
from urban_renewal_agent.application.mysql_keyword_retrieval import MysqlKeywordRetrievalService
from urban_renewal_agent.application.semantic_retrieval import SemanticRetrievalService
from urban_renewal_agent.config import AppSettings
from urban_renewal_agent.infrastructure.embeddings import BgeSmallZhEmbedder
from urban_renewal_agent.infrastructure.milvus_repository import MilvusVectorRepository
from urban_renewal_agent.infrastructure.mysql_keyword_repository import MysqlKeywordRepository
from urban_renewal_agent.infrastructure.openai_compatible_generator import (
    OpenAICompatibleAnswerGenerator,
    OpenAICompatibleSettings,
)


@dataclass(frozen=True)
class ApiRuntime:
    """One shared dependency graph for the lifetime of a FastAPI application."""

    settings: AppSettings
    keyword_retrieval_service: MysqlKeywordRetrievalService
    hybrid_retrieval_service: HybridRetrievalService
    grounded_answer_service: GroundedAnswerService


def build_api_runtime(settings: AppSettings | None = None) -> ApiRuntime:
    """Build reusable adapters without opening databases or loading the embedding model yet."""

    resolved_settings = settings or AppSettings.from_environment()
    keyword_repository = MysqlKeywordRepository(resolved_settings.mysql)
    keyword_retrieval_service = MysqlKeywordRetrievalService(keyword_repository)
    semantic_retrieval_service = SemanticRetrievalService(
        BgeSmallZhEmbedder(),
        MilvusVectorRepository(resolved_settings.milvus),
    )
    hybrid_retrieval_service = HybridRetrievalService(
        keyword_retrieval_service,
        semantic_retrieval_service,
        keyword_repository,
    )
    grounded_answer_service = GroundedAnswerService(
        hybrid_retrieval_service,
        OpenAICompatibleAnswerGenerator(OpenAICompatibleSettings.from_environment()),
    )
    return ApiRuntime(
        settings=resolved_settings,
        keyword_retrieval_service=keyword_retrieval_service,
        hybrid_retrieval_service=hybrid_retrieval_service,
        grounded_answer_service=grounded_answer_service,
    )