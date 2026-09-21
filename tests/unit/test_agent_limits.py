"""Protect program-enforced limits in the A1 task executor."""

from __future__ import annotations

from urban_renewal_agent.agent.application.task_service import AgentTaskService, TaskLimits
from urban_renewal_agent.agent.domain.models import TaskCreateRequest
from urban_renewal_agent.agent.infrastructure.fake_policy_query import FakePolicyQueryAdapter
from urban_renewal_agent.agent.infrastructure.sqlite_task_repository import SqliteTaskRepository


def test_max_steps_prevents_policy_tool_scheduling(tmp_path) -> None:
    service = AgentTaskService(
        SqliteTaskRepository(tmp_path / "tasks.sqlite3"),
        FakePolicyQueryAdapter(),
        limits=TaskLimits(max_steps=0),
    )

    task = service.create(TaskCreateRequest(query="查询公共服务设施政策依据"))

    assert task.status == "failed"
    assert task.failure["category"] == "tool_call_limit_reached"
    assert task.tool_calls == []
