from fastapi.testclient import TestClient

from urban_renewal_agent.api.main import app


def test_health_endpoint_does_not_require_external_services() -> None:
    response = TestClient(app).get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "0.1.0"}
