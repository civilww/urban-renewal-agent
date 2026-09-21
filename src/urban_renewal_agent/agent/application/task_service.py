"""A bounded state machine for tasks using only registered policy tools."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol
from uuid import uuid4

from urban_renewal_agent.agent.domain.models import (
    TASK_STATUSES,
    TERMINAL_STATUSES,
    AgentTask,
    PolicyQueryInput,
    PolicyQueryResult,
    TaskCreateRequest,
)


class TaskRepository(Protocol):
    """Storage boundary for Agent tasks."""

    def save(self, task: AgentTask) -> None: ...

    def get(self, task_id: str) -> AgentTask | None: ...

    def mark_unfinished_interrupted(self) -> int: ...


class PolicyQueryAdapter(Protocol):
    """The only A1 external capability available to the task service."""

    def query(self, request: PolicyQueryInput) -> PolicyQueryResult: ...


@dataclass(frozen=True)
class TaskLimits:
    """Conservative defaults that remain configurable outside user input."""

    timeout_seconds: int = 60
    max_steps: int = 4
    max_tool_calls: int = 2
    max_read_retries: int = 1


class TaskNotFoundError(LookupError):
    """Raised when a public operation names no persisted task."""


class TaskStateError(ValueError):
    """Raised when an operation is invalid for the current task state."""


class AgentTaskService:
    """Persist, execute, and expose a small deterministic policy-query workflow."""

    def __init__(
        self,
        repository: TaskRepository,
        policy_query: PolicyQueryAdapter,
        *,
        limits: TaskLimits | None = None,
    ) -> None:
        self._repository = repository
        self._policy_query = policy_query
        self._limits = limits or TaskLimits()
        self._repository.mark_unfinished_interrupted()

    def create(self, request: TaskCreateRequest) -> AgentTask:
        """Persist a task before running its bounded, deterministic A1 workflow."""

        task = AgentTask.create(request)
        self._repository.save(task)
        return self._run(task)

    def get(self, task_id: str) -> AgentTask:
        """Return a task without exposing storage paths or implementation objects."""

        task = self._repository.get(task_id)
        if task is None:
            raise TaskNotFoundError(task_id)
        return task

    def add_message(self, task_id: str, message: str) -> AgentTask:
        """Resume a clarification task using appended, auditable user context."""

        task = self.get(task_id)
        if task.status != "waiting_user":
            raise TaskStateError("only waiting_user tasks can receive supplementary information")
        task.messages.append(message)
        self._transition(task, "queued", stage="intake")
        return self._run(task)

    def cancel(self, task_id: str) -> AgentTask:
        """Prevent any later local scheduling for a non-terminal task."""

        task = self.get(task_id)
        if task.status in TERMINAL_STATUSES:
            raise TaskStateError("terminal tasks cannot be cancelled")
        self._transition(task, "cancelled", stage="completed")
        return task

    def _run(self, task: AgentTask) -> AgentTask:
        if task.status != "queued":
            raise TaskStateError("only queued tasks may run")
        self._transition(task, "running", stage="intake")
        if not _is_policy_question(task.query):
            task.response = "这是普通咨询；当前 A1 后端未调用政策资料库。"
            self._transition(task, "succeeded", stage="completed")
            return task
        if len(task.tool_calls) >= min(self._limits.max_tool_calls, self._limits.max_steps):
            return self._fail(task, "tool_call_limit_reached", retryable=False)

        tool_input = PolicyQueryInput(
            task_id=task.task_id,
            tool_call_id=str(uuid4()),
            query=task.query,
            city=task.city,
            limit=task.limit,
            context=tuple(task.messages),
        )
        result = self._policy_query.query(tool_input)
        task.tool_calls.append(
            {
                "tool_call_id": tool_input.tool_call_id,
                "tool_name": "policy_query",
                "input": tool_input.to_dict(),
                "result": result.to_dict(),
            }
        )
        task.touch()
        self._repository.save(task)
        return self._apply_policy_result(task, result)

    def _apply_policy_result(self, task: AgentTask, result: PolicyQueryResult) -> AgentTask:
        if result.execution_status != "completed":
            return self._fail(task, "invalid_response" if result.execution_status == "invalid_response" else "tool_unavailable", retryable=result.retryable, message=result.message)
        if result.business_status == "grounded":
            task.response = result.answer
            task.artifacts.append({"kind": "policy_sources", "sources": list(result.source_snapshot)})
            self._transition(task, "succeeded", stage="completed")
            return task
        if result.business_status == "clarification_needed":
            task.response = result.message or "需要补充文件线索后才能继续。"
            self._transition(task, "waiting_user", stage="policy_query")
            return task
        if result.business_status == "insufficient_evidence":
            task.response = result.message or "资料不足，无法确认。"
            self._transition(task, "succeeded", stage="completed")
            return task
        if result.business_status == "model_unavailable":
            task.response = result.message or "可用依据已保存，但回答生成暂不可用。"
            task.artifacts.append({"kind": "policy_sources", "sources": list(result.source_snapshot)})
            self._transition(task, "succeeded", stage="completed")
            return task
        if result.business_status == "citation_validation_failed":
            return self._fail(task, "citation_validation_failed", retryable=False)
        return self._fail(task, "unexpected_policy_result", retryable=False)

    def _fail(
        self, task: AgentTask, category: str, *, retryable: bool, message: str | None = None
    ) -> AgentTask:
        task.failure = {"category": category, "retryable": retryable, "message": message}
        self._transition(task, "failed", stage="completed")
        return task

    def _transition(self, task: AgentTask, status: str, *, stage: str) -> None:
        if status not in TASK_STATUSES:
            raise ValueError(f"unknown task status: {status}")
        task.status = status
        task.stage = stage
        task.touch()
        self._repository.save(task)


def _is_policy_question(query: str) -> bool:
    """Keep A1 deterministic; a future model classifier needs its own confirmed spec."""

    policy_terms = ("政策", "依据", "规定", "条例", "标准", "第", "法规")
    return any(term in query for term in policy_terms)
