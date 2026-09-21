"""HTTP contract tests for the standalone A1 Agent application."""

from __future__ import annotations

from fastapi.testclient import TestClient

from urban_renewal_agent.agent.api.main import create_agent_app
from urban_renewal_agent.agent.application.task_service import AgentTaskService
from urban_renewal_agent.agent.infrastructure.fake_policy_query import FakePolicyQueryAdapter
from urban_renewal_agent.agent.infrastructure.sqlite_task_repository import SqliteTaskRepository


def _client(tmp_path) -> TestClient:
    service = AgentTaskService(SqliteTaskRepository(tmp_path / "tasks.sqlite3"), FakePolicyQueryAdapter())
    return TestClient(create_agent_app(service_factory=lambda: service))


def test_create_and_read_policy_task(tmp_path) -> None:
    with _client(tmp_path) as client:
        created = client.post("/agent/tasks", json={"query": "查询公共服务设施政策依据"})
        task_id = created.json()["task_id"]
        fetched = client.get(f"/agent/tasks/{task_id}")

    assert created.status_code == 202
    assert created.json()["status"] == "succeeded"
    assert fetched.status_code == 200
    assert fetched.json()["task_id"] == task_id


def test_clarification_message_resumes_same_task(tmp_path) -> None:
    with _client(tmp_path) as client:
        created = client.post("/agent/tasks", json={"query": "第十条"}).json()
        resumed = client.post(
            f"/agent/tasks/{created['task_id']}/messages",
            json={"message": "城乡规划法"},
        )

    assert resumed.status_code == 202
    assert resumed.json()["status"] == "succeeded"


def test_unknown_task_and_invalid_input_are_explicit(tmp_path) -> None:
    with _client(tmp_path) as client:
        missing = client.get("/agent/tasks/does-not-exist")
        invalid = client.post("/agent/tasks", json={"query": "", "limit": 9})

    assert missing.status_code == 404
    assert invalid.status_code == 422
