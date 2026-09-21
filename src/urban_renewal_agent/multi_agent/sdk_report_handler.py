"""A2A SDK JSON-RPC adapter for persisted deterministic report drafts."""

from __future__ import annotations

from a2a.server.context import ServerCallContext
from a2a.types.a2a_pb2 import (
    AgentCard,
    CancelTaskRequest,
    GetTaskRequest,
    Message,
    SendMessageRequest,
    Task,
)
from a2a.utils.errors import TaskNotFoundError, UnsupportedOperationError
from google.protobuf.json_format import MessageToDict, ParseDict

from urban_renewal_agent.multi_agent.report_contracts import ReportTaskRequest
from urban_renewal_agent.multi_agent.report_service import ReportAgentService, report_a2a_task
from urban_renewal_agent.multi_agent.sdk_policy_handler import PolicySdkRequestHandler


class ReportSdkRequestHandler(PolicySdkRequestHandler):
    """Reuse SDK capability rejections while exposing the Report Agent's own store."""

    def __init__(self, service: ReportAgentService, agent_card: AgentCard) -> None:
        self._report_service = service
        self._agent_card = agent_card

    async def on_message_send(
        self, params: SendMessageRequest, context: ServerCallContext
    ) -> Task | Message:
        return _as_sdk_task(
            self._report_service.submit(_report_request(MessageToDict(params.message)))
        )

    async def on_get_task(self, params: GetTaskRequest, context: ServerCallContext) -> Task | None:
        task = self._report_service.get(params.id)
        if task is None:
            raise TaskNotFoundError(message="task not found")
        return _as_sdk_task(task)

    async def on_cancel_task(
        self, params: CancelTaskRequest, context: ServerCallContext
    ) -> Task | None:
        raise UnsupportedOperationError(
            message="A4 report drafts are immutable; submit a revision task"
        )


def _report_request(message: dict[str, object]) -> ReportTaskRequest:
    if message.get("role") not in {"ROLE_USER", "user"}:
        raise UnsupportedOperationError(message="only user A2A messages are accepted")
    parts = message.get("parts")
    if not isinstance(parts, list) or len(parts) != 1 or not isinstance(parts[0], dict):
        raise UnsupportedOperationError(message="exactly one cityagent data part is required")
    payload = parts[0].get("data")
    if not isinstance(payload, dict):
        raise UnsupportedOperationError(message="report data must be an object")
    normalized = dict(payload)
    slide_count = normalized.pop("slideCount", normalized.get("slide_count"))
    normalized["slide_count"] = (
        int(slide_count)
        if isinstance(slide_count, float) and slide_count.is_integer()
        else slide_count
    )
    return ReportTaskRequest.from_dict(normalized)


def _as_sdk_task(record: dict[str, object]) -> Task:
    return ParseDict(report_a2a_task(record), Task())
