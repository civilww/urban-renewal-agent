"""M1 minimum tests for the authenticated local A2A policy path."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from urban_renewal_agent.agent.domain.models import PolicyQueryResult
from urban_renewal_agent.multi_agent.api import create_policy_app
from urban_renewal_agent.multi_agent.contracts import POLICY_TASK_SCHEMA_VERSION, a2a_task_dict
from urban_renewal_agent.multi_agent.repository import SqliteJsonStore
from urban_renewal_agent.multi_agent.services import CoordinatorService, PolicyAgentService


class M1A2AMinimumTests(unittest.TestCase):
    """Keep A2A authorization, immutable RAG failure and idempotent mapping observable."""

    def test_policy_card_and_message_require_local_token_and_a2a_version(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            service = _policy_service(Path(directory))
            app = create_policy_app(service_factory=lambda: service, shared_token="test-token")
            with TestClient(app) as client:
                self.assertEqual(client.get("/.well-known/agent-card.json").status_code, 401)
                card = client.get(
                    "/.well-known/agent-card.json", headers=_headers(include_version=False)
                )
                self.assertEqual(card.status_code, 200)
                self.assertEqual(card.json()["supportedInterfaces"][0]["protocolVersion"], "1.0")
                self.assertEqual(
                    client.post(
                        "/message:send", headers=_headers(False), json=_message()
                    ).status_code,
                    400,
                )

    def test_tool_failure_is_an_a2a_failure_without_claims_or_model_path(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            service = _policy_service(Path(directory))
            app = create_policy_app(service_factory=lambda: service, shared_token="test-token")
            with TestClient(app) as client:
                response = client.post(
                    "/message:send", headers=_headers(), json=_message("remote-001")
                )
            self.assertEqual(response.status_code, 200)
            task = response.json()
            artifact = task["artifacts"][0]["parts"][0]["data"]
            self.assertEqual(task["id"], "remote-001")
            self.assertEqual(task["status"]["state"], "TASK_STATE_FAILED")
            self.assertEqual(task["metadata"]["businessStatus"], "tool_unavailable")
            self.assertEqual(artifact["generation_path"], "rag_answer")
            self.assertEqual(artifact["claims"], [])
            self.assertIsNone(artifact["answer"])

    def test_duplicate_idempotency_key_preserves_one_parent_remote_mapping(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "m1.sqlite3"
            policy = _policy_service(Path(directory))
            client = _LoopbackPolicyClient(policy)
            coordinator = CoordinatorService(SqliteJsonStore(database), client)
            request = _request()
            first = coordinator.submit(request)
            second = coordinator.submit(request)
            recovered = SqliteJsonStore(database).get_parent(str(first["task_id"]))
            self.assertEqual(client.call_count, 1)
            self.assertEqual(first["task_id"], second["task_id"])
            self.assertEqual(first["remote_task_id"], second["remote_task_id"])
            self.assertEqual(recovered["remote_task_id"], first["remote_task_id"])


class _UnavailablePolicyAdapter:
    def query(self, request: object) -> PolicyQueryResult:
        return PolicyQueryResult(
            execution_status="tool_unavailable",
            retryable=False,
            message="RAG offline for test",
        )


class _LoopbackPolicyClient:
    def __init__(self, service: PolicyAgentService) -> None:
        self.service = service
        self.call_count = 0

    def submit(self, request: object, remote_task_id: str) -> dict[str, object]:
        self.call_count += 1
        return a2a_task_dict(self.service.submit(request, remote_task_id=remote_task_id))


def _policy_service(directory: Path) -> PolicyAgentService:
    return PolicyAgentService(
        SqliteJsonStore(directory / "policy.sqlite3"), _UnavailablePolicyAdapter()
    )


def _request() -> object:
    from urban_renewal_agent.multi_agent.contracts import PolicyTaskRequest

    return PolicyTaskRequest(
        query="居住区公共服务设施配置政策依据",
        city="上海市",
        session_id="session-001",
        idempotency_key="idem-001",
    )


def _headers(include_version: bool = True) -> dict[str, str]:
    headers = {"Authorization": "Bearer test-token"}
    if include_version:
        headers["A2A-Version"] = "1.0"
    return headers


def _message(remote_task_id: str = "remote-001") -> dict[str, object]:
    return {
        "message": {
            "role": "ROLE_USER",
            "metadata": {"remoteTaskId": remote_task_id},
            "parts": [
                {
                    "data": {
                        "schema_version": POLICY_TASK_SCHEMA_VERSION,
                        "query": "居住区公共服务设施配置政策依据",
                        "city": "上海市",
                        "session_id": "session-001",
                        "idempotency_key": "idem-001",
                    }
                }
            ],
        }
    }
