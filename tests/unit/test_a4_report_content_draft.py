"""Tests for the no-model, no-file A4 report draft boundary."""

from __future__ import annotations

import unittest

from urban_renewal_agent.multi_agent.report_contracts import (
    REPORT_TASK_SCHEMA_VERSION,
    ReportTaskRequest,
    render_report_draft,
)


class ReportContentDraftTests(unittest.TestCase):
    def test_grounded_policy_artifact_becomes_versioned_cited_draft(self) -> None:
        request = ReportTaskRequest.from_dict(
            {
                "schema_version": REPORT_TASK_SCHEMA_VERSION,
                "policy_artifact": _grounded_artifact(),
                "audience": "非技术听众",
                "slide_count": 6,
                "session_id": "session-001",
                "idempotency_key": "report-001",
            }
        )

        status, artifact = render_report_draft(request)

        self.assertEqual(status, "draft_ready")
        self.assertEqual(artifact["business_status"], "draft_ready")
        draft = artifact["draft"]
        self.assertIsInstance(draft, dict)
        self.assertEqual(len(draft["pages"]), 6)
        self.assertEqual(draft["pages"][2]["citation_ids"], ["chunk-001"])

    def test_unavailable_policy_result_never_becomes_report_content(self) -> None:
        rejected = _grounded_artifact()
        rejected["business_status"] = "tool_unavailable"
        request = ReportTaskRequest.from_dict(
            {
                "schema_version": REPORT_TASK_SCHEMA_VERSION,
                "policy_artifact": rejected,
                "audience": "非技术听众",
                "slide_count": 6,
                "session_id": "session-001",
                "idempotency_key": "report-002",
            }
        )

        status, artifact = render_report_draft(request)

        self.assertEqual(status, "policy_artifact_not_accepted")
        self.assertIsNone(artifact["draft"])


def _grounded_artifact() -> dict[str, object]:
    return {
        "schema_version": "cityagent.policy-task.v1",
        "generation_path": "rag_answer",
        "business_status": "grounded",
        "answer": "应合理配置公共服务设施。〔chunk-001〕",
        "source_snapshot": [{"chunk_id": "chunk-001", "title": "示例依据"}],
    }
