"""SDK JSON-RPC binding tests for the persisted M1 coordinator service."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from urban_renewal_agent.agent.domain.models import PolicyQueryResult
from urban_renewal_agent.multi_agent.api import create_coordinator_app
from urban_renewal_agent.multi_agent.contracts import POLICY_TASK_SCHEMA_VERSION, a2a_task_dict
from urban_renewal_agent.multi_agent.repository import SqliteJsonStore
from urban_renewal_agent.multi_agent.services import CoordinatorService, PolicyAgentService


class M1SdkJsonRpcTests(unittest.TestCase):
    """Prove the SDK transport reaches the same coordinator task persistence."""

    def test_send_message_and_get_task_use_a2a_sdk_jsonrpc(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            policy = PolicyAgentService(
                SqliteJsonStore(Path(directory) / "policy.sqlite3"), _UnavailableAdapter()
            )
            coordinator = CoordinatorService(
                SqliteJsonStore(Path(directory) / "coordinator.sqlite3"), _LoopbackClient(policy)
            )
            app = create_coordinator_app(
                service_factory=lambda: coordinator,
                shared_token="sdk-test-token",
            )
            with TestClient(app) as client:
                created = client.post("/", headers=_headers(), json=_send_message())
                self.assertEqual(created.status_code, 200)
                task = created.json()["result"]["task"]
                self.assertEqual(task["status"]["state"], "TASK_STATE_FAILED")
                fetched = client.post("/", headers=_headers(), json=_get_task(task["id"]))

            self.assertEqual(fetched.status_code, 200)
            self.assertEqual(fetched.json()["result"]["id"], task["id"])


class _UnavailableAdapter:
    def query(self, request: object) -> PolicyQueryResult:
        return PolicyQueryResult(
            execution_status="tool_unavailable",
            retryable=False,
            message="RAG unavailable in SDK transport test",
        )


class _LoopbackClient:
    def __init__(self, policy: PolicyAgentService) -> None:
        self._policy = policy

    def submit(self, request: object, remote_task_id: str) -> dict[str, object]:
        return a2a_task_dict(self._policy.submit(request, remote_task_id=remote_task_id))

    def cancel(self, remote_task_id: str) -> dict[str, object]:
        return a2a_task_dict(self._policy.cancel(remote_task_id))

    def get(self, remote_task_id: str) -> dict[str, object] | None:
        task = self._policy.get(remote_task_id)
        return None if task is None else a2a_task_dict(task)


def _headers() -> dict[str, str]:
    return {"Authorization": "Bearer sdk-test-token", "A2A-Version": "1.0"}


def _send_message() -> dict[str, object]:
    return {
        "jsonrpc": "2.0",
        "id": "request-001",
        "method": "SendMessage",
        "params": {
            "message": {
                "role": "ROLE_USER",
                "parts": [
                    {
                        "data": {
                            "schema_version": POLICY_TASK_SCHEMA_VERSION,
                            "query": "居住区公共服务设施配置政策依据",
                            "city": "上海市",
                            "session_id": "sdk-session",
                            "idempotency_key": "sdk-idempotency-001",
                        }
                    }
                ],
            }
        },
    }


def _get_task(task_id: str) -> dict[str, object]:
    return {
        "jsonrpc": "2.0",
        "id": "request-002",
        "method": "GetTask",
        "params": {"id": task_id},
    }
