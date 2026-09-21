"""Lifecycle tests for M1 continuation, revision, cancellation and reconciliation."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from urban_renewal_agent.agent.domain.models import PolicyQueryResult
from urban_renewal_agent.multi_agent.contracts import PolicyTaskRequest, a2a_task_dict
from urban_renewal_agent.multi_agent.repository import SqliteJsonStore
from urban_renewal_agent.multi_agent.services import (
    CoordinatorService,
    PolicyAgentService,
    PolicyTaskLimits,
)


class M1LifecycleTests(unittest.TestCase):
    """Protect the A2A lifecycle boundaries required by the confirmed M1 spec."""

    def test_clarification_reuses_remote_task_and_preserves_prior_artifact_version(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            adapter = _SequenceAdapter(
                (_result("clarification_needed"), _result("insufficient_evidence"))
            )
            policy = PolicyAgentService(
                SqliteJsonStore(Path(directory) / "policy.sqlite3"), adapter
            )
            client = _LoopbackClient(policy)
            coordinator = CoordinatorService(
                SqliteJsonStore(Path(directory) / "parent.sqlite3"), client
            )
            first = coordinator.submit(_request("first"))
            resumed = coordinator.submit(
                _request("second", file_hint="GB 50180-2018"), str(first["task_id"])
            )

            self.assertEqual(first["a2a_status"], "input-required")
            self.assertEqual(resumed["task_id"], first["task_id"])
            self.assertEqual(resumed["remote_task_id"], first["remote_task_id"])
            self.assertEqual(resumed["a2a_status"], "completed")
            self.assertEqual(adapter.call_count, 2)
            self.assertEqual(len(resumed["artifact_history"]), 1)

    def test_terminal_revision_creates_related_new_parent_and_remote_task(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            policy = PolicyAgentService(
                SqliteJsonStore(Path(directory) / "policy.sqlite3"),
                _SequenceAdapter((_result("grounded"),)),
            )
            coordinator = CoordinatorService(
                SqliteJsonStore(Path(directory) / "parent.sqlite3"), _LoopbackClient(policy)
            )
            first = coordinator.submit(_request("first"))
            revision = coordinator.submit(_request("revision"), str(first["task_id"]))

            self.assertEqual(first["a2a_status"], "completed")
            self.assertNotEqual(revision["task_id"], first["task_id"])
            self.assertNotEqual(revision["remote_task_id"], first["remote_task_id"])
            self.assertEqual(revision["related_parent_task_id"], first["task_id"])

    def test_cancel_and_reconcile_keep_parent_and_remote_states_aligned(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            policy = PolicyAgentService(
                SqliteJsonStore(Path(directory) / "policy.sqlite3"),
                _SequenceAdapter((_result("clarification_needed"),)),
            )
            coordinator = CoordinatorService(
                SqliteJsonStore(Path(directory) / "parent.sqlite3"), _LoopbackClient(policy)
            )
            waiting = coordinator.submit(_request("first"))
            cancelled = coordinator.cancel(str(waiting["task_id"]))
            reconciled = coordinator.reconcile(str(waiting["task_id"]))

            self.assertEqual(cancelled["a2a_status"], "cancelled")
            self.assertEqual(reconciled["a2a_status"], "cancelled")
            self.assertTrue(reconciled["last_reconciled_at"])

    def test_tool_budget_stops_a_second_policy_execution_without_calling_rag(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            adapter = _SequenceAdapter((_result("clarification_needed"), _result("grounded")))
            policy = PolicyAgentService(
                SqliteJsonStore(Path(directory) / "policy.sqlite3"),
                adapter,
                limits=PolicyTaskLimits(max_tool_calls=1),
            )
            task = policy.submit(_request("first"), remote_task_id="remote-1")
            blocked = policy.submit(_request("second", file_hint="线索"), remote_task_id="remote-1")

            self.assertEqual(task["a2a_status"], "input-required")
            self.assertEqual(blocked["a2a_status"], "failed")
            self.assertEqual(blocked["business_status"], "tool_budget_exhausted")
            self.assertEqual(adapter.call_count, 1)


class _SequenceAdapter:
    def __init__(self, results: tuple[PolicyQueryResult, ...]) -> None:
        self._results = results
        self.call_count = 0

    def query(self, request: object) -> PolicyQueryResult:
        result = self._results[min(self.call_count, len(self._results) - 1)]
        self.call_count += 1
        return result


class _LoopbackClient:
    def __init__(self, policy: PolicyAgentService) -> None:
        self._policy = policy

    def submit(self, request: PolicyTaskRequest, remote_task_id: str) -> dict[str, object]:
        return a2a_task_dict(self._policy.submit(request, remote_task_id=remote_task_id))

    def cancel(self, remote_task_id: str) -> dict[str, object]:
        return a2a_task_dict(self._policy.cancel(remote_task_id))

    def get(self, remote_task_id: str) -> dict[str, object] | None:
        task = self._policy.get(remote_task_id)
        return None if task is None else a2a_task_dict(task)


def _request(idempotency_key: str, file_hint: str | None = None) -> PolicyTaskRequest:
    return PolicyTaskRequest(
        query="居住区公共服务设施配置政策依据",
        city="上海市",
        session_id="session-001",
        idempotency_key=idempotency_key,
        file_hint=file_hint,
    )


def _result(status: str) -> PolicyQueryResult:
    return PolicyQueryResult(
        execution_status="completed",
        retryable=False,
        business_status=status,
        answer="依据结果" if status == "grounded" else "",
        message="需要补充文件线索" if status == "clarification_needed" else "资料不足",
        source_snapshot=({"chunk_id": "chunk-001"},),
    )
