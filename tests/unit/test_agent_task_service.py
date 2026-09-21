"""Unit tests for A1's task state machine with no external services."""

from __future__ import annotations

from pathlib import Path

import pytest

from urban_renewal_agent.agent.application.task_service import AgentTaskService, TaskStateError
from urban_renewal_agent.agent.domain.models import AgentTask, TaskCreateRequest
from urban_renewal_agent.agent.infrastructure.fake_policy_query import FakePolicyQueryAdapter
from urban_renewal_agent.agent.infrastructure.sqlite_task_repository import SqliteTaskRepository


def _service(tmp_path: Path) -> AgentTaskService:
    return AgentTaskService(SqliteTaskRepository(tmp_path / "tasks.sqlite3"), FakePolicyQueryAdapter())


def test_grounded_policy_query_persists_source_snapshot(tmp_path: Path) -> None:
    task = _service(tmp_path).create(TaskCreateRequest(query="查询公共服务设施政策依据"))

    assert task.status == "succeeded"
    assert task.response == "模拟依据：居住区公共服务设施应结合政策要求配置。"
    assert task.tool_calls[0]["tool_name"] == "policy_query"
    assert task.artifacts[0]["sources"][0]["chunk_id"] == "fake-policy-chunk-001"


def test_normal_consultation_does_not_call_policy_tool(tmp_path: Path) -> None:
    task = _service(tmp_path).create(TaskCreateRequest(query="你好，介绍一下你自己"))

    assert task.status == "succeeded"
    assert task.tool_calls == []
    assert task.response == "这是普通咨询；当前 A1 后端未调用政策资料库。"


def test_clarification_resumes_the_same_task_after_user_context(tmp_path: Path) -> None:
    service = _service(tmp_path)
    task = service.create(TaskCreateRequest(query="第十条有什么要求"))

    assert task.status == "waiting_user"
    resumed = service.add_message(task.task_id, "文件线索：城乡规划法")

    assert resumed.task_id == task.task_id
    assert resumed.status == "succeeded"
    assert len(resumed.tool_calls) == 2


def test_tool_failure_is_not_reported_as_missing_evidence(tmp_path: Path) -> None:
    task = _service(tmp_path).create(TaskCreateRequest(query="查询政策依据，服务不可用"))

    assert task.status == "failed"
    assert task.failure == {
        "category": "tool_unavailable",
        "retryable": True,
        "message": "政策工具连接失败。",
    }


def test_citation_validation_failure_never_exposes_intercepted_text(tmp_path: Path) -> None:
    task = _service(tmp_path).create(TaskCreateRequest(query="政策依据引用校验失败"))

    assert task.status == "failed"
    assert task.failure["category"] == "citation_validation_failed"
    assert task.response is None
    assert "不得暴露" not in str(task.to_dict())


def test_cancelled_clarification_task_cannot_receive_more_messages(tmp_path: Path) -> None:
    service = _service(tmp_path)
    task = service.create(TaskCreateRequest(query="第十条"))
    cancelled = service.cancel(task.task_id)

    assert cancelled.status == "cancelled"
    with pytest.raises(TaskStateError):
        service.add_message(task.task_id, "城乡规划法")


def test_restart_marks_running_task_as_interrupted(tmp_path: Path) -> None:
    repository = SqliteTaskRepository(tmp_path / "tasks.sqlite3")
    task = AgentTask.create(TaskCreateRequest(query="查询政策依据"))
    task.status = "running"
    repository.save(task)

    AgentTaskService(repository, FakePolicyQueryAdapter())
    restored = repository.get(task.task_id)

    assert restored is not None
    assert restored.status == "interrupted"
    assert restored.failure["category"] == "process_interrupted"
