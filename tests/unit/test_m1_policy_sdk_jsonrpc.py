"""SDK JSON-RPC binding tests for the M1 RAG-only policy Agent."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from urban_renewal_agent.agent.domain.models import PolicyQueryResult
from urban_renewal_agent.multi_agent.api import create_policy_app
from urban_renewal_agent.multi_agent.contracts import POLICY_TASK_SCHEMA_VERSION
from urban_renewal_agent.multi_agent.repository import SqliteJsonStore
from urban_renewal_agent.multi_agent.services import PolicyAgentService


class M1PolicySdkJsonRpcTests(unittest.TestCase):
    """Prove the policy Agent's SDK transport keeps the RAG-only failure boundary."""

    def test_send_message_uses_sdk_jsonrpc_and_preserves_tool_failure(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            policy = PolicyAgentService(
                SqliteJsonStore(Path(directory) / "policy.sqlite3"), _UnavailableAdapter()
            )
            app = create_policy_app(service_factory=lambda: policy, shared_token="policy-sdk-token")
            with TestClient(app) as client:
                response = client.post("/", headers=_headers(), json=_send_message())

            self.assertEqual(response.status_code, 200)
            task = response.json()["result"]["task"]
            artifact = task["artifacts"][0]["parts"][0]["data"]
            self.assertEqual(task["status"]["state"], "TASK_STATE_FAILED")
            self.assertEqual(artifact["generation_path"], "rag_answer")
            self.assertEqual(artifact["claims"], [])
            self.assertIsNone(artifact["answer"])


class _UnavailableAdapter:
    def query(self, request: object) -> PolicyQueryResult:
        return PolicyQueryResult(
            execution_status="tool_unavailable",
            retryable=False,
            message="RAG unavailable in SDK policy test",
        )


def _headers() -> dict[str, str]:
    return {"Authorization": "Bearer policy-sdk-token", "A2A-Version": "1.0"}


def _send_message() -> dict[str, object]:
    return {
        "jsonrpc": "2.0",
        "id": "policy-request-001",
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
                            "session_id": "policy-sdk-session",
                            "idempotency_key": "policy-sdk-idempotency-001",
                        }
                    }
                ],
            }
        },
    }
