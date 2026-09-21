"""Standalone FastAPI application for A1 task creation and inspection."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import cast

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from urban_renewal_agent import __version__
from urban_renewal_agent.agent.application.task_service import (
    AgentTaskService,
    TaskNotFoundError,
    TaskStateError,
)
from urban_renewal_agent.agent.domain.models import TaskCreateRequest
from urban_renewal_agent.agent.infrastructure.fake_policy_query import FakePolicyQueryAdapter
from urban_renewal_agent.agent.infrastructure.http_policy_query import HttpPolicyQueryAdapter
from urban_renewal_agent.agent.infrastructure.sqlite_task_repository import SqliteTaskRepository

ServiceFactory = Callable[[], AgentTaskService]


class TaskCreateBody(BaseModel):
    """Validated public task input; callers cannot supply tool names or filesystem paths."""

    query: str = Field(..., min_length=1, max_length=2000)
    city: str = Field("上海市", min_length=1, max_length=100)
    limit: int = Field(5, ge=1, le=5)
    session_id: str | None = Field(None, max_length=200)


class TaskMessageBody(BaseModel):
    """Supplemental user context only for a clarification task."""

    message: str = Field(..., min_length=1, max_length=2000)


def create_agent_app(*, service_factory: ServiceFactory | None = None) -> FastAPI:
    """Create an isolated Agent API without importing or changing the RAG app."""

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        application.state.agent_task_service = (service_factory or _build_default_service)()
        yield

    application = FastAPI(
        title="Urban Renewal Agent Task API",
        version=__version__,
        lifespan=lifespan,
    )

    @application.get("/health", tags=["system"])
    def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    @application.post("/agent/tasks", status_code=202, tags=["tasks"])
    def create_task(body: TaskCreateBody, request: Request) -> dict[str, object]:
        task = _service(request).create(
            TaskCreateRequest(
                query=body.query,
                city=body.city,
                limit=body.limit,
                session_id=body.session_id,
            )
        )
        return task.to_dict()

    @application.get("/agent/tasks/{task_id}", tags=["tasks"])
    def get_task(task_id: str, request: Request) -> dict[str, object]:
        try:
            return _service(request).get(task_id).to_dict()
        except TaskNotFoundError as error:
            raise HTTPException(status_code=404, detail="task not found") from error

    @application.post("/agent/tasks/{task_id}/messages", status_code=202, tags=["tasks"])
    def add_message(task_id: str, body: TaskMessageBody, request: Request) -> dict[str, object]:
        try:
            return _service(request).add_message(task_id, body.message).to_dict()
        except TaskNotFoundError as error:
            raise HTTPException(status_code=404, detail="task not found") from error
        except TaskStateError as error:
            raise HTTPException(status_code=409, detail=str(error)) from error

    @application.post("/agent/tasks/{task_id}/cancel", tags=["tasks"])
    def cancel_task(task_id: str, request: Request) -> dict[str, object]:
        try:
            return _service(request).cancel(task_id).to_dict()
        except TaskNotFoundError as error:
            raise HTTPException(status_code=404, detail="task not found") from error
        except TaskStateError as error:
            raise HTTPException(status_code=409, detail=str(error)) from error

    return application


def _service(request: Request) -> AgentTaskService:
    return cast(AgentTaskService, request.app.state.agent_task_service)


def _build_default_service() -> AgentTaskService:
    configured_path = os.environ.get("AGENT_TASK_DB", "data/local/agent_tasks.sqlite3")
    rag_api_base_url = os.environ.get("RAG_API_BASE_URL")
    policy_query = HttpPolicyQueryAdapter(rag_api_base_url) if rag_api_base_url else FakePolicyQueryAdapter()
    return AgentTaskService(SqliteTaskRepository(Path(configured_path)), policy_query)
