"""SDK JSON-RPC coverage for the Report Agent's persisted content drafts."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from urban_renewal_agent.multi_agent.report_api import create_report_app
from urban_renewal_agent.multi_agent.report_service import ReportAgentService
from urban_renewal_agent.multi_agent.repository import SqliteJsonStore


class ReportSdkJsonRpcTests(unittest.TestCase):
    def test_send_message_and_get_task_share_the_report_store(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            app = create_report_app(
                shared_token="sdk-token",
                service_factory=lambda: ReportAgentService(
                    SqliteJsonStore(Path(directory) / "report.sqlite3")
                ),
            )
            headers = {"Authorization": "Bearer sdk-token", "A2A-Version": "1.0"}
            with TestClient(app) as client:
                created = client.post("/", headers=headers, json=_send()).json()["result"]["task"]
                fetched = client.post(
                    "/",
                    headers=headers,
                    json={
                        "jsonrpc": "2.0",
                        "id": "get-001",
                        "method": "GetTask",
                        "params": {"id": created["id"]},
                    },
                ).json()["result"]

        self.assertEqual(created["id"], fetched["id"])
        self.assertEqual(fetched["metadata"]["businessStatus"], "draft_ready")


def _send() -> dict[str, object]:
    return {
        "jsonrpc": "2.0",
        "id": "send-001",
        "method": "SendMessage",
        "params": {
            "message": {
                "role": "ROLE_USER",
                "parts": [
                    {
                        "data": {
                            "schema_version": "cityagent.report-task.v1",
                            "policy_artifact": {
                                "schema_version": "cityagent.policy-task.v1",
                                "generation_path": "rag_answer",
                                "business_status": "grounded",
                                "answer": "依据正文。〔chunk-001〕",
                                "source_snapshot": [{"chunk_id": "chunk-001"}],
                            },
                            "audience": "非技术听众",
                            "slide_count": 6,
                            "session_id": "sdk",
                            "idempotency_key": "sdk-001",
                        }
                    }
                ],
            }
        },
    }
