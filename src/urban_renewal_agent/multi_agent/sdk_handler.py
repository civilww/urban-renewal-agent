"""A2A SDK JSON-RPC adapter over the M1 coordinator's persisted task service."""

from __future__ import annotations

from collections.abc import AsyncGenerator

from a2a.server.context import ServerCallContext
from a2a.server.events import Event
from a2a.server.request_handlers.request_handler import RequestHandler
from a2a.types.a2a_pb2 import (
    AgentCard,
    CancelTaskRequest,
    DeleteTaskPushNotificationConfigRequest,
    GetExtendedAgentCardRequest,
    GetTaskPushNotificationConfigRequest,
    GetTaskRequest,
    ListTaskPushNotificationConfigsRequest,
    ListTaskPushNotificationConfigsResponse,
    ListTasksRequest,
    ListTasksResponse,
    Message,
    SendMessageRequest,
    SubscribeToTaskRequest,
    Task,
    TaskPushNotificationConfig,
)
from a2a.utils.errors import TaskNotFoundError, UnsupportedOperationError
from google.protobuf.json_format import MessageToDict, ParseDict

from urban_renewal_agent.multi_agent.contracts import PolicyTaskRequest
from urban_renewal_agent.multi_agent.services import CoordinatorService, coordinator_a2a_task


class CoordinatorSdkRequestHandler(RequestHandler):
    """Use SDK transport parsing while retaining the M1 SQLite task source of truth."""

    def __init__(self, service: CoordinatorService, agent_card: AgentCard) -> None:
        self._service = service
        self._agent_card = agent_card

    async def on_message_send(
        self, params: SendMessageRequest, context: ServerCallContext
    ) -> Task | Message:
        message = MessageToDict(params.message)
        request = _policy_request(message)
        parent_task_id = params.message.task_id or None
        return _as_sdk_task(self._service.submit(request, parent_task_id))

    async def on_get_task(self, params: GetTaskRequest, context: ServerCallContext) -> Task | None:
        try:
            return _as_sdk_task(self._service.reconcile(params.id))
        except LookupError as error:
            raise TaskNotFoundError(message="task not found") from error

    async def on_cancel_task(
        self, params: CancelTaskRequest, context: ServerCallContext
    ) -> Task | None:
        try:
            return _as_sdk_task(self._service.cancel(params.id))
        except LookupError as error:
            raise TaskNotFoundError(message="task not found") from error

    async def on_list_tasks(
        self, params: ListTasksRequest, context: ServerCallContext
    ) -> ListTasksResponse:
        raise UnsupportedOperationError(message="M1 exposes task lookup by opaque ID only")

    async def on_message_send_stream(
        self, params: SendMessageRequest, context: ServerCallContext
    ) -> AsyncGenerator[Event]:
        raise UnsupportedOperationError(message="M1 does not enable streaming")
        yield Task()

    async def on_create_task_push_notification_config(
        self, params: TaskPushNotificationConfig, context: ServerCallContext
    ) -> TaskPushNotificationConfig:
        raise UnsupportedOperationError(message="M1 does not enable push notifications")

    async def on_get_task_push_notification_config(
        self, params: GetTaskPushNotificationConfigRequest, context: ServerCallContext
    ) -> TaskPushNotificationConfig:
        raise UnsupportedOperationError(message="M1 does not enable push notifications")

    async def on_subscribe_to_task(
        self, params: SubscribeToTaskRequest, context: ServerCallContext
    ) -> AsyncGenerator[Event]:
        raise UnsupportedOperationError(message="M1 does not enable streaming")
        yield Task()

    async def on_list_task_push_notification_configs(
        self, params: ListTaskPushNotificationConfigsRequest, context: ServerCallContext
    ) -> ListTaskPushNotificationConfigsResponse:
        raise UnsupportedOperationError(message="M1 does not enable push notifications")

    async def on_delete_task_push_notification_config(
        self, params: DeleteTaskPushNotificationConfigRequest, context: ServerCallContext
    ) -> None:
        raise UnsupportedOperationError(message="M1 does not enable push notifications")

    async def on_get_extended_agent_card(
        self, params: GetExtendedAgentCardRequest, context: ServerCallContext
    ) -> AgentCard:
        return self._agent_card


def _policy_request(message: dict[str, object]) -> PolicyTaskRequest:
    if message.get("role") not in {"ROLE_USER", "user"}:
        raise UnsupportedOperationError(message="only user A2A messages are accepted")
    parts = message.get("parts")
    if not isinstance(parts, list) or len(parts) != 1 or not isinstance(parts[0], dict):
        raise UnsupportedOperationError(message="exactly one cityagent data part is required")
    return PolicyTaskRequest.from_dict(parts[0].get("data"))


def _as_sdk_task(record: dict[str, object]) -> Task:
    return ParseDict(coordinator_a2a_task(record), Task())
