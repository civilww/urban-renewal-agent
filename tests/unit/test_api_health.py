from unittest.mock import Mock

from fastapi.testclient import TestClient

from urban_renewal_agent.api.main import create_app
from urban_renewal_agent.api.runtime import ApiRuntime
from urban_renewal_agent.config import AppSettings, MilvusSettings, MysqlSettings


def test_health_endpoint_does_not_require_external_services() -> None:
    application = create_app(runtime_factory=lambda: _unconfigured_runtime())

    with TestClient(application) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "0.1.0"}


def test_one_lifespan_reuses_one_runtime_for_multiple_requests() -> None:
    runtime = _unconfigured_runtime()
    runtime_factory = Mock(return_value=runtime)
    application = create_app(runtime_factory=runtime_factory)

    with TestClient(application) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/health").status_code == 200
        assert application.state.runtime is runtime

    runtime_factory.assert_called_once_with()


def test_search_without_mysql_credentials_returns_503_without_database_access() -> None:
    application = create_app(runtime_factory=lambda: _unconfigured_runtime())

    with TestClient(application) as client:
        response = client.get("/search", params={"query": "居住区公共服务设施"})

    assert response.status_code == 503
    assert response.json()["detail"] == "MySQL credentials are not configured."


def _unconfigured_runtime() -> ApiRuntime:
    settings = AppSettings(
        mysql=MysqlSettings(
            host="127.0.0.1",
            port=3306,
            database="urban_renewal_agent_test",
            user="",
            password="",
        ),
        milvus=MilvusSettings(
            uri="http://127.0.0.1:19530",
            database="urban_renewal_agent_test",
            collection="document_chunks_bge_small_zh_v1",
            vector_dim=512,
        ),
    )
    return ApiRuntime(
        settings=settings,
        keyword_retrieval_service=None,
        hybrid_retrieval_service=None,
        grounded_answer_service=None,
    )