"""Stable domain contracts for the first constrained Agent workflow."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

TASK_STATUSES = frozenset(
    {"queued", "running", "waiting_user", "succeeded", "failed", "cancelled", "interrupted"}
)
TERMINAL_STATUSES = frozenset({"succeeded", "failed", "cancelled", "interrupted"})


def utc_now() -> str:
    """Return an unambiguous, serializable UTC timestamp."""

    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class TaskCreateRequest:
    """User input accepted by the task service after HTTP validation."""

    query: str
    city: str = "上海市"
    limit: int = 5
    session_id: str | None = None


@dataclass(frozen=True)
class PolicyQueryInput:
    """Whitelisted input passed to a policy adapter, never an arbitrary command."""

    task_id: str
    tool_call_id: str
    query: str
    city: str
    limit: int
    attempt: int = 1
    context: tuple[str, ...] = ()
    contract_version: str = "v1"

    def to_dict(self) -> dict[str, object]:
        return {
            "task_id": self.task_id,
            "tool_call_id": self.tool_call_id,
            "contract_version": self.contract_version,
            "query": self.query,
            "city": self.city,
            "limit": self.limit,
            "attempt": self.attempt,
            "context": list(self.context),
        }


@dataclass(frozen=True)
class PolicyQueryResult:
    """Normalized result from a fake or future HTTP policy adapter."""

    execution_status: str
    retryable: bool
    business_status: str | None = None
    answer: str | None = None
    message: str | None = None
    retrieval_mode: str | None = None
    citations: tuple[dict[str, object], ...] = ()
    source_snapshot: tuple[dict[str, object], ...] = ()
    diagnostics: dict[str, object] = field(default_factory=dict)

    def to_dict(self) -> dict[str, object]:
        return {
            "execution": {"status": self.execution_status, "retryable": self.retryable},
            "business": {
                "status": self.business_status,
                "answer": None if self.business_status == "citation_validation_failed" else self.answer,
                "message": "政策回答因引用校验失败而被安全拦截。" if self.business_status == "citation_validation_failed" else self.message,
                "retrieval_mode": self.retrieval_mode,
                "citations": list(self.citations),
            },
            "source_snapshot": list(self.source_snapshot),
            "diagnostics": self.diagnostics,
        }


@dataclass
class AgentTask:
    """Persisted state for one user-visible task, excluding secrets and hidden reasoning."""

    task_id: str
    query: str
    city: str
    limit: int
    session_id: str | None
    status: str = "queued"
    stage: str = "intake"
    messages: list[str] = field(default_factory=list)
    tool_calls: list[dict[str, object]] = field(default_factory=list)
    artifacts: list[dict[str, object]] = field(default_factory=list)
    failure: dict[str, object] | None = None
    response: str | None = None
    created_at: str = field(default_factory=utc_now)
    updated_at: str = field(default_factory=utc_now)

    @classmethod
    def create(cls, request: TaskCreateRequest) -> AgentTask:
        """Create a queued task with a server-owned opaque identifier."""

        return cls(
            task_id=str(uuid4()),
            query=request.query,
            city=request.city,
            limit=request.limit,
            session_id=request.session_id,
        )

    def touch(self) -> None:
        """Record each persisted state transition."""

        self.updated_at = utc_now()

    def to_dict(self) -> dict[str, object]:
        return {
            "task_id": self.task_id,
            "session_id": self.session_id,
            "status": self.status,
            "stage": self.stage,
            "request_snapshot": {"query": self.query, "city": self.city, "limit": self.limit},
            "messages": list(self.messages),
            "tool_calls": list(self.tool_calls),
            "artifacts": list(self.artifacts),
            "failure": self.failure,
            "response": self.response,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> AgentTask:
        """Restore a task written by this version of the local task repository."""

        snapshot = dict(payload["request_snapshot"])
        return cls(
            task_id=str(payload["task_id"]),
            session_id=payload.get("session_id"),
            status=str(payload["status"]),
            stage=str(payload["stage"]),
            query=str(snapshot["query"]),
            city=str(snapshot["city"]),
            limit=int(snapshot["limit"]),
            messages=list(payload.get("messages", [])),
            tool_calls=list(payload.get("tool_calls", [])),
            artifacts=list(payload.get("artifacts", [])),
            failure=payload.get("failure"),
            response=payload.get("response"),
            created_at=str(payload["created_at"]),
            updated_at=str(payload["updated_at"]),
        )
