"""Local FastAPI A2A REST endpoints for the M1 coordinator and policy Agent."""

from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path
from typing import Any, cast

from a2a.server.request_handlers.response_helpers import agent_card_to_dict
from a2a.server.routes import add_a2a_routes_to_fastapi, create_jsonrpc_routes
from a2a.types.a2a_pb2 import AgentCapabilities, AgentCard, AgentInterface, AgentSkill
from fastapi import FastAPI, HTTPException, Request

from urban_renewal_agent import __version__
from urban_renewal_agent.agent.infrastructure.http_policy_query import HttpPolicyQueryAdapter
from urban_renewal_agent.application.policy_decision import PolicyDecisionService
from urban_renewal_agent.infrastructure.policy_decision_adapters import (
    HttpPolicyEvidenceQuery,
    LocalPeftPolicyDecisionModel,
    LocalPeftPolicyDecisionModelSettings,
    OpenAICompatiblePolicyDecisionModel,
    PolicyDecisionModelSettings,
)
from urban_renewal_agent.multi_agent.contracts import (
    A2A_PROTOCOL_VERSION,
    PolicyTaskRequest,
    a2a_task_dict,
)
from urban_renewal_agent.multi_agent.http_report_client import HttpReportAgentClient
from urban_renewal_agent.multi_agent.report_coordination import CoordinatorReportService
from urban_renewal_agent.multi_agent.repository import SqliteJsonStore
from urban_renewal_agent.multi_agent.sdk_handler import CoordinatorSdkRequestHandler
from urban_renewal_agent.multi_agent.sdk_policy_handler import PolicySdkRequestHandler
from urban_renewal_agent.multi_agent.services import (
    CoordinatorService,
    HttpPolicyAgentClient,
    PolicyAgentService,
    coordinator_a2a_task,
)


def create_policy_app(
    *,
    service_factory: Callable[[], PolicyAgentService] | None = None,
    shared_token: str | None = None,
) -> FastAPI:
    """Create the RAG-only policy Agent with an authenticated A2A REST boundary."""

    token = _required_token(shared_token)
    application = FastAPI(title="Urban Renewal Policy A2A Agent", version=__version__)
    _common_routes(application, token, role="policy")

    policy_service = (service_factory or _build_default_policy_service)()
    application.state.policy_service = policy_service
    add_a2a_routes_to_fastapi(
        application,
        jsonrpc_routes=create_jsonrpc_routes(
            PolicySdkRequestHandler(policy_service, _agent_card("policy")),
            rpc_url="/",
        ),
    )

    @application.post("/message:send", tags=["A2A: REST"])
    def send_message(body: dict[str, Any], request: Request) -> dict[str, object]:
        payload, remote_task_id, _ = _parse_message(body)
        return a2a_task_dict(
            _policy_service(request, service_factory).submit(payload, remote_task_id=remote_task_id)
        )

    @application.post("/tasks/{task_id}:cancel", tags=["A2A: REST"])
    def cancel_task(task_id: str, request: Request) -> dict[str, object]:
        try:
            return a2a_task_dict(_policy_service(request, service_factory).cancel(task_id))
        except LookupError as error:
            raise HTTPException(status_code=404, detail="task not found") from error
        except ValueError as error:
            raise HTTPException(status_code=409, detail=str(error)) from error

    @application.get("/tasks/{task_id}", tags=["A2A: REST"])
    def get_task(task_id: str, request: Request) -> dict[str, object]:
        task = _policy_service(request, service_factory).get(task_id)
        if task is None:
            raise HTTPException(status_code=404, detail="task not found")
        return a2a_task_dict(task)

    return application


def create_coordinator_app(
    *,
    service_factory: Callable[[], CoordinatorService] | None = None,
    report_service_factory: Callable[[], CoordinatorReportService] | None = None,
    shared_token: str | None = None,
) -> FastAPI:
    """Create the local coordinator that stores parent/remote A2A task mappings."""

    token = _required_token(shared_token)
    application = FastAPI(title="Urban Renewal Coordinator A2A Agent", version=__version__)
    _common_routes(application, token, role="coordinator")

    coordinator_service = (service_factory or _build_default_coordinator_service)()
    application.state.coordinator_service = coordinator_service
    application.state.coordinator_report_service = (
        report_service_factory or (lambda: _build_default_coordinator_report_service(token))
    )()
    add_a2a_routes_to_fastapi(
        application,
        jsonrpc_routes=create_jsonrpc_routes(
            CoordinatorSdkRequestHandler(coordinator_service, _agent_card("coordinator")),
            rpc_url="/",
        ),
    )

    @application.post("/message:send", tags=["A2A: REST"])
    def send_message(body: dict[str, Any], request: Request) -> dict[str, object]:
        payload, _, parent_task_id = _parse_message(body)
        return coordinator_a2a_task(
            _coordinator_service(request, service_factory).submit(payload, parent_task_id)
        )

    @application.post("/tasks/{task_id}/report", tags=["A2A: REST"])
    def create_report(task_id: str, body: dict[str, object], request: Request) -> dict[str, object]:
        try:
            return _coordinator_report_service(request, report_service_factory).submit(
                task_id, **_report_dispatch_payload(body)
            )
        except LookupError as error:
            raise HTTPException(status_code=404, detail="policy parent task not found") from error
        except (TypeError, ValueError) as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        except RuntimeError as error:
            raise HTTPException(status_code=503, detail="Report Agent unavailable") from error

    @application.post("/reports/{mapping_id}/revisions", tags=["A2A: REST"])
    def revise_report(
        mapping_id: str, body: dict[str, object], request: Request
    ) -> dict[str, object]:
        report_service = _coordinator_report_service(request, report_service_factory)
        previous = report_service.get(mapping_id)
        if previous is None:
            raise HTTPException(status_code=404, detail="report mapping not found")
        try:
            return report_service.submit(
                str(previous["policy_parent_task_id"]),
                **_report_dispatch_payload(body),
                revision_of=mapping_id,
            )
        except (TypeError, ValueError) as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        except RuntimeError as error:
            raise HTTPException(status_code=503, detail="Report Agent unavailable") from error

    @application.get("/tasks/{task_id}", tags=["A2A: REST"])
    def get_task(task_id: str, request: Request) -> dict[str, object]:
        try:
            task = _coordinator_service(request, service_factory).reconcile(task_id)
        except LookupError:
            raise HTTPException(status_code=404, detail="task not found")
        return coordinator_a2a_task(task)

    @application.post("/tasks/{task_id}:cancel", tags=["A2A: REST"])
    def cancel_task(task_id: str, request: Request) -> dict[str, object]:
        try:
            return coordinator_a2a_task(
                _coordinator_service(request, service_factory).cancel(task_id)
            )
        except LookupError as error:
            raise HTTPException(status_code=404, detail="task not found") from error
        except ValueError as error:
            raise HTTPException(status_code=409, detail=str(error)) from error

    return application


def _common_routes(application: FastAPI, token: str, *, role: str) -> None:
    card = _agent_card(role)

    @application.middleware("http")
    async def local_a2a_auth(request: Request, call_next: Callable[..., Any]) -> Any:
        if request.url.path == "/health":
            return await call_next(request)
        if request.headers.get("Authorization") != f"Bearer {token}":
            from fastapi.responses import JSONResponse

            return JSONResponse(status_code=401, content={"detail": "A2A bearer token required"})
        if (
            request.url.path != "/.well-known/agent-card.json"
            and request.headers.get("A2A-Version") != A2A_PROTOCOL_VERSION
        ):
            from fastapi.responses import JSONResponse

            return JSONResponse(status_code=400, content={"detail": "A2A-Version 1.0 required"})
        return await call_next(request)

    @application.get("/health", tags=["system"])
    def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    @application.get("/.well-known/agent-card.json", tags=["A2A: Agent Card"])
    def agent_card() -> dict[str, object]:
        return cast(dict[str, object], agent_card_to_dict(card))


def _agent_card(role: str) -> AgentCard:
    return AgentCard(
        name=f"cityagent-{role}",
        description=f"Internal-only Urban Renewal {role} Agent.",
        version=__version__,
        supported_interfaces=[
            AgentInterface(
                url="http://127.0.0.1",
                protocol_binding="HTTP+JSON/REST",
                protocol_version=A2A_PROTOCOL_VERSION,
            )
        ],
        capabilities=AgentCapabilities(streaming=False, push_notifications=False),
        default_input_modes=["application/json"],
        default_output_modes=["application/json"],
        skills=[
            AgentSkill(
                id=f"{role}-policy-task",
                name=role,
                description="cityagent.policy-task.v1",
                tags=["internal", "policy"],
            )
        ],
    )


def _parse_message(body: object) -> tuple[PolicyTaskRequest, str | None, str | None]:
    if not isinstance(body, dict) or not isinstance(body.get("message"), dict):
        raise HTTPException(status_code=422, detail="A2A message is required")
    message = dict(body["message"])
    if message.get("role") not in {"ROLE_USER", "user"}:
        raise HTTPException(status_code=422, detail="only user A2A messages are accepted")
    parts = message.get("parts")
    if not isinstance(parts, list) or len(parts) != 1 or not isinstance(parts[0], dict):
        raise HTTPException(status_code=422, detail="exactly one data part is required")
    try:
        payload = PolicyTaskRequest.from_dict(parts[0].get("data"))
    except (TypeError, ValueError) as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    metadata = message.get("metadata")
    remote_task_id = dict(metadata).get("remoteTaskId") if isinstance(metadata, dict) else None
    parent_task_id = message.get("taskId")
    if parent_task_id is not None and not isinstance(parent_task_id, str):
        raise HTTPException(status_code=422, detail="taskId must be a string")
    remote_task_id = remote_task_id or parent_task_id
    if remote_task_id is not None and not isinstance(remote_task_id, str):
        raise HTTPException(status_code=422, detail="remoteTaskId must be a string")
    return payload, remote_task_id, parent_task_id


def _policy_service(
    request: Request, factory: Callable[[], PolicyAgentService] | None
) -> PolicyAgentService:
    if not hasattr(request.app.state, "policy_service"):
        request.app.state.policy_service = (factory or _build_default_policy_service)()
    return cast(PolicyAgentService, request.app.state.policy_service)


def _coordinator_service(
    request: Request, factory: Callable[[], CoordinatorService] | None
) -> CoordinatorService:
    if not hasattr(request.app.state, "coordinator_service"):
        request.app.state.coordinator_service = (factory or _build_default_coordinator_service)()
    return cast(CoordinatorService, request.app.state.coordinator_service)


def _build_default_policy_service() -> PolicyAgentService:
    base_url = os.environ.get("RAG_API_BASE_URL", "http://127.0.0.1:8000")
    database = Path(os.environ.get("M1_POLICY_TASK_DB", "data/local/m1_policy_tasks.sqlite3"))
    generation_path = os.environ.get("M1_POLICY_GENERATION_PATH", "rag_answer")
    store = SqliteJsonStore(database)
    if generation_path == "policy_decision_model":
        return PolicyAgentService(
            store,
            decision_service=PolicyDecisionService(
                HttpPolicyEvidenceQuery(base_url), _build_policy_decision_model()
            ),
        )
    if generation_path != "rag_answer":
        raise RuntimeError("M1_POLICY_GENERATION_PATH must be rag_answer or policy_decision_model")
    return PolicyAgentService(store, HttpPolicyQueryAdapter(base_url))


def _build_policy_decision_model() -> object:
    """Select one explicit F2 adapter without loading weights during application startup."""

    provider = os.environ.get("M1_POLICY_MODEL_PROVIDER", "openai_compatible")
    if provider == "openai_compatible":
        return OpenAICompatiblePolicyDecisionModel(PolicyDecisionModelSettings.from_environment())
    if provider == "local_peft":
        return LocalPeftPolicyDecisionModel(LocalPeftPolicyDecisionModelSettings.from_environment())
    raise RuntimeError("M1_POLICY_MODEL_PROVIDER must be openai_compatible or local_peft")


def _build_default_coordinator_service() -> CoordinatorService:
    token = _required_token(None)
    database = Path(
        os.environ.get("M1_COORDINATOR_TASK_DB", "data/local/m1_coordinator_tasks.sqlite3")
    )
    policy_url = os.environ.get("M1_POLICY_A2A_URL", "http://127.0.0.1:8011")
    return CoordinatorService(SqliteJsonStore(database), HttpPolicyAgentClient(policy_url, token))


def _required_token(value: str | None) -> str:
    token = value if value is not None else os.environ.get("CITYAGENT_A2A_SHARED_TOKEN")
    if not token or not token.strip():
        raise RuntimeError("CITYAGENT_A2A_SHARED_TOKEN must be configured")
    return token.strip()


def _coordinator_report_service(
    request: Request, factory: Callable[[], CoordinatorReportService] | None
) -> CoordinatorReportService:
    if not hasattr(request.app.state, "coordinator_report_service"):
        request.app.state.coordinator_report_service = (
            factory or _build_default_coordinator_report_service
        )()
    return cast(CoordinatorReportService, request.app.state.coordinator_report_service)


def _build_default_coordinator_report_service(token: str | None = None) -> CoordinatorReportService:
    token = _required_token(token)
    parent_database = Path(
        os.environ.get("M1_COORDINATOR_TASK_DB", "data/local/m1_coordinator_tasks.sqlite3")
    )
    mapping_database = Path(
        os.environ.get(
            "A4_COORDINATOR_REPORT_MAP_DB", "data/local/a4_coordinator_report_mappings.sqlite3"
        )
    )
    report_url = os.environ.get("A4_REPORT_A2A_URL", "http://127.0.0.1:8013")
    return CoordinatorReportService(
        SqliteJsonStore(parent_database), mapping_database, HttpReportAgentClient(report_url, token)
    )


def _report_dispatch_payload(body: object) -> dict[str, object]:
    if not isinstance(body, dict) or set(body) - {"audience", "slide_count", "template_preference"}:
        raise ValueError("report request has unsupported fields")
    audience, slide_count, preference = (
        body.get("audience"),
        body.get("slide_count"),
        body.get("template_preference"),
    )
    if not isinstance(audience, str) or not audience.strip():
        raise ValueError("audience must be a non-empty string")
    if (
        not isinstance(slide_count, int)
        or isinstance(slide_count, bool)
        or not 6 <= slide_count <= 8
    ):
        raise ValueError("slide_count must be an integer from 6 to 8")
    if preference is not None and not isinstance(preference, str):
        raise TypeError("template_preference must be a string when supplied")
    return {
        "audience": audience.strip(),
        "slide_count": slide_count,
        "template_preference": preference.strip()
        if isinstance(preference, str) and preference.strip()
        else None,
    }
