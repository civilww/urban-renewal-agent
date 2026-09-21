"""Authenticated A2A REST boundary for the deterministic A4 Report Agent."""

from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path
from typing import Any, cast

from a2a.server.routes import add_a2a_routes_to_fastapi, create_jsonrpc_routes
from fastapi import FastAPI, HTTPException, Request

from urban_renewal_agent import __version__
from urban_renewal_agent.multi_agent.api import _agent_card, _common_routes, _required_token
from urban_renewal_agent.multi_agent.report_contracts import ReportTaskRequest
from urban_renewal_agent.multi_agent.report_service import ReportAgentService, report_a2a_task
from urban_renewal_agent.multi_agent.repository import SqliteJsonStore
from urban_renewal_agent.multi_agent.sdk_report_handler import ReportSdkRequestHandler


def create_report_app(
    *,
    service_factory: Callable[[], ReportAgentService] | None = None,
    shared_token: str | None = None,
) -> FastAPI:
    """Create the no-model, no-file report-content A2A service."""

    token = _required_token(shared_token)
    application = FastAPI(title="Urban Renewal Report A2A Agent", version=__version__)
    _common_routes(application, token, role="report")
    application.state.report_service = (service_factory or _build_default_report_service)()
    add_a2a_routes_to_fastapi(
        application,
        jsonrpc_routes=create_jsonrpc_routes(
            ReportSdkRequestHandler(application.state.report_service, _agent_card("report")),
            rpc_url="/",
        ),
    )

    @application.post("/message:send", tags=["A2A: REST"])
    def send_message(body: dict[str, Any], request: Request) -> dict[str, object]:
        return report_a2a_task(
            _report_service(request, service_factory).submit(_parse_message(body))
        )

    @application.get("/tasks/{task_id}", tags=["A2A: REST"])
    def get_task(task_id: str, request: Request) -> dict[str, object]:
        task = _report_service(request, service_factory).get(task_id)
        if task is None:
            raise HTTPException(status_code=404, detail="task not found")
        return report_a2a_task(task)

    return application


def _parse_message(body: object) -> ReportTaskRequest:
    if not isinstance(body, dict) or not isinstance(body.get("message"), dict):
        raise HTTPException(status_code=422, detail="A2A message is required")
    message = dict(body["message"])
    parts = message.get("parts")
    if (
        message.get("role") not in {"ROLE_USER", "user"}
        or not isinstance(parts, list)
        or len(parts) != 1
    ):
        raise HTTPException(status_code=422, detail="exactly one user data part is required")
    try:
        return ReportTaskRequest.from_dict(
            parts[0].get("data") if isinstance(parts[0], dict) else None
        )
    except (TypeError, ValueError) as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


def _report_service(
    request: Request, factory: Callable[[], ReportAgentService] | None
) -> ReportAgentService:
    if not hasattr(request.app.state, "report_service"):
        request.app.state.report_service = (factory or _build_default_report_service)()
    return cast(ReportAgentService, request.app.state.report_service)


def _build_default_report_service() -> ReportAgentService:
    database = Path(os.environ.get("A4_REPORT_TASK_DB", "data/local/a4_report_tasks.sqlite3"))
    return ReportAgentService(SqliteJsonStore(database))
