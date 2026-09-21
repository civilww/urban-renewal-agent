"""Deterministic M1 policy execution and coordinator forwarding services."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4

from urban_renewal_agent.agent.application.task_service import PolicyQueryAdapter
from urban_renewal_agent.agent.domain.models import PolicyQueryInput
from urban_renewal_agent.application.policy_decision import PolicyDecisionService
from urban_renewal_agent.domain.policy_decision_models import PolicyDecisionRequest
from urban_renewal_agent.multi_agent.contracts import (
    A2A_PROTOCOL_VERSION,
    POLICY_TASK_SCHEMA_VERSION,
    PolicyTaskRequest,
    a2a_task_dict,
    artifact_from_policy_decision,
    artifact_from_policy_result,
)
from urban_renewal_agent.multi_agent.repository import SqliteJsonStore


class PolicyAgentClient(Protocol):
    """Controlled A2A client boundary used only by the coordinator."""

    def submit(self, request: PolicyTaskRequest, remote_task_id: str) -> dict[str, object]: ...

    def cancel(self, remote_task_id: str) -> dict[str, object]: ...

    def get(self, remote_task_id: str) -> dict[str, object] | None: ...


@dataclass(frozen=True)
class PolicyTaskLimits:
    """Bound the registered RAG tool without adding a model fallback."""

    max_tool_calls: int = 2
    max_model_calls: int = 1


class PolicyAgentService:
    """Run exactly one registered RAG policy tool and store its resulting artifact."""

    def __init__(
        self,
        repository: SqliteJsonStore,
        policy_query: PolicyQueryAdapter | None = None,
        *,
        limits: PolicyTaskLimits | None = None,
        decision_service: PolicyDecisionService | None = None,
    ) -> None:
        self._repository = repository
        if (policy_query is None) == (decision_service is None):
            raise ValueError("configure exactly one policy execution path")
        self._policy_query = policy_query
        self._decision_service = decision_service
        self._limits = limits or PolicyTaskLimits()
        if self._limits.max_tool_calls < 1 or self._limits.max_model_calls < 1:
            raise ValueError("max_tool_calls must be at least one")

    def submit(
        self, request: PolicyTaskRequest, *, remote_task_id: str | None = None
    ) -> dict[str, object]:
        task_id = remote_task_id or str(uuid4())
        existing = self._repository.get_policy(task_id)
        if existing is not None and existing["a2a_status"] != "input-required":
            return existing
        if existing is not None and int(existing["tool_call_count"]) >= self._limits.max_tool_calls:
            return self._budget_exhausted(existing)
        if self._decision_service is not None:
            return self._submit_decision(request, task_id, existing)
        if self._policy_query is None:
            raise RuntimeError("policy query path is not configured")
        result = self._policy_query.query(
            PolicyQueryInput(
                task_id=task_id,
                tool_call_id=str(uuid4()),
                query=request.query,
                city=request.city,
                limit=5,
                context=(request.file_hint,) if request.file_hint else (),
            )
        )
        a2a_status, business_status, artifact = artifact_from_policy_result(result)
        record: dict[str, object] = {
            "task_id": task_id,
            "context_id": request.session_id,
            "artifact_id": str(uuid4()),
            "a2a_status": a2a_status,
            "business_status": business_status,
            "artifact": artifact,
            "artifact_history": (
                list(existing.get("artifact_history", [])) + [dict(existing["artifact"])]
                if existing is not None
                else []
            ),
            "tool_call_count": int(existing.get("tool_call_count", 0)) + 1 if existing else 1,
            "request": request.to_dict(),
        }
        if existing is None:
            return self._repository.save_policy_once(record)
        self._repository.save_policy(record)
        return record

    def get(self, task_id: str) -> dict[str, object] | None:
        return self._repository.get_policy(task_id)

    def _submit_decision(
        self,
        request: PolicyTaskRequest,
        task_id: str,
        existing: dict[str, object] | None,
    ) -> dict[str, object]:
        if (
            existing is not None
            and int(existing.get("model_call_count", 0)) >= self._limits.max_model_calls
        ):
            return self._model_budget_exhausted(existing)
        if self._decision_service is None:
            raise RuntimeError("policy decision path is not configured")
        result = self._decision_service.decide(
            PolicyDecisionRequest(query=request.query, city=request.city)
        )
        a2a_status, business_status, artifact = artifact_from_policy_decision(result)
        model_calls = 1 if result.audit.get("model_called") is True else 0
        record: dict[str, object] = {
            "task_id": task_id,
            "context_id": request.session_id,
            "artifact_id": str(uuid4()),
            "a2a_status": a2a_status,
            "business_status": business_status,
            "artifact": artifact,
            "artifact_history": (
                list(existing.get("artifact_history", [])) + [dict(existing["artifact"])]
                if existing is not None
                else []
            ),
            "tool_call_count": int(existing.get("tool_call_count", 0)) + 1 if existing else 1,
            "model_call_count": int(existing.get("model_call_count", 0)) + model_calls
            if existing
            else model_calls,
            "request": request.to_dict(),
        }
        if existing is None:
            return self._repository.save_policy_once(record)
        self._repository.save_policy(record)
        return record

    def _model_budget_exhausted(self, existing: dict[str, object]) -> dict[str, object]:
        artifact = dict(existing["artifact"])
        artifact.update(
            {
                "business_status": "model_budget_exhausted",
                "answer": None,
                "message": "策略模型调用预算已用尽。",
                "claims": [],
            }
        )
        record = dict(existing)
        record.update(
            {
                "artifact_id": str(uuid4()),
                "a2a_status": "failed",
                "business_status": "model_budget_exhausted",
                "artifact": artifact,
                "artifact_history": list(existing.get("artifact_history", []))
                + [dict(existing["artifact"])],
            }
        )
        self._repository.save_policy(record)
        return record

    def cancel(self, task_id: str) -> dict[str, object]:
        """Cancel only an input-required remote task; terminal history remains immutable."""

        existing = self._repository.get_policy(task_id)
        if existing is None:
            raise LookupError(task_id)
        if existing["a2a_status"] != "input-required":
            raise ValueError("only input-required policy tasks can be cancelled")
        artifact = dict(existing["artifact"])
        artifact.update({"business_status": "cancelled", "answer": None, "message": "任务已取消。"})
        record = dict(existing)
        record.update(
            {
                "artifact_id": str(uuid4()),
                "a2a_status": "cancelled",
                "business_status": "cancelled",
                "artifact": artifact,
                "artifact_history": list(existing.get("artifact_history", []))
                + [dict(existing["artifact"])],
            }
        )
        self._repository.save_policy(record)
        return record

    def _budget_exhausted(self, existing: dict[str, object]) -> dict[str, object]:
        artifact = dict(existing["artifact"])
        artifact.update(
            {
                "business_status": "tool_budget_exhausted",
                "answer": None,
                "message": "政策工具调用预算已用尽。",
                "claims": [],
            }
        )
        record = dict(existing)
        record.update(
            {
                "artifact_id": str(uuid4()),
                "a2a_status": "failed",
                "business_status": "tool_budget_exhausted",
                "artifact": artifact,
                "artifact_history": list(existing.get("artifact_history", []))
                + [dict(existing["artifact"])],
            }
        )
        self._repository.save_policy(record)
        return record


@dataclass(frozen=True)
class HttpPolicyAgentClient:
    """Use only the local policy Agent's constrained A2A REST endpoint."""

    base_url: str
    shared_token: str
    timeout_seconds: float = 15.0

    def submit(self, request: PolicyTaskRequest, remote_task_id: str) -> dict[str, object]:
        body = {
            "message": {
                "role": "ROLE_USER",
                "taskId": remote_task_id,
                "metadata": {"remoteTaskId": remote_task_id},
                "parts": [{"data": request.to_dict()}],
            },
            "configuration": {"returnImmediately": False},
        }
        raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
        http_request = Request(
            f"{self.base_url.rstrip('/')}/message:send",
            data=raw,
            headers=self._headers(content_type=True),
            method="POST",
        )
        try:
            with urlopen(http_request, timeout=self.timeout_seconds) as response:
                return _validated_a2a_task(json.loads(response.read().decode("utf-8")))
        except (
            HTTPError,
            URLError,
            OSError,
            TimeoutError,
            TypeError,
            UnicodeDecodeError,
            json.JSONDecodeError,
            ValueError,
        ):
            return _tool_unavailable_task(remote_task_id, request.session_id)

    def cancel(self, remote_task_id: str) -> dict[str, object]:
        http_request = Request(
            f"{self.base_url.rstrip('/')}/tasks/{remote_task_id}:cancel",
            data=b"{}",
            headers=self._headers(content_type=True),
            method="POST",
        )
        try:
            with urlopen(http_request, timeout=self.timeout_seconds) as response:
                return _validated_a2a_task(json.loads(response.read().decode("utf-8")))
        except (
            HTTPError,
            URLError,
            OSError,
            TimeoutError,
            TypeError,
            UnicodeDecodeError,
            json.JSONDecodeError,
        ):
            return _tool_unavailable_task(remote_task_id, "")

    def get(self, remote_task_id: str) -> dict[str, object] | None:
        http_request = Request(
            f"{self.base_url.rstrip('/')}/tasks/{remote_task_id}",
            headers=self._headers(),
            method="GET",
        )
        try:
            with urlopen(http_request, timeout=self.timeout_seconds) as response:
                return _validated_a2a_task(json.loads(response.read().decode("utf-8")))
        except (
            HTTPError,
            URLError,
            OSError,
            TimeoutError,
            TypeError,
            UnicodeDecodeError,
            json.JSONDecodeError,
        ):
            return None

    def _headers(self, *, content_type: bool = False) -> dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self.shared_token}",
            "A2A-Version": A2A_PROTOCOL_VERSION,
            "Accept": "application/json",
        }
        if content_type:
            headers["Content-Type"] = "application/json"
        return headers


class CoordinatorService:
    """Persist parent/remote mappings and never re-generate the policy artifact."""

    def __init__(self, repository: SqliteJsonStore, policy_client: PolicyAgentClient) -> None:
        self._repository = repository
        self._policy_client = policy_client

    def submit(
        self, request: PolicyTaskRequest, parent_task_id: str | None = None
    ) -> dict[str, object]:
        if parent_task_id:
            existing = self._require_parent(parent_task_id)
            if existing["a2a_status"] == "input-required":
                remote_task = self._policy_client.submit(request, str(existing["remote_task_id"]))
                record = _parent_record(
                    str(existing["task_id"]), remote_task, request, previous=existing
                )
                record["idempotency_key"] = existing["idempotency_key"]
                self._repository.save_parent(record)
                return record
            return self._create_revision(request, existing)
        existing = self._repository.get_parent_by_idempotency(request.idempotency_key)
        if existing is not None:
            return existing
        return self._create_parent(request)

    def cancel(self, parent_task_id: str) -> dict[str, object]:
        existing = self._require_parent(parent_task_id)
        remote_task = self._policy_client.cancel(str(existing["remote_task_id"]))
        record = _parent_record(
            str(existing["task_id"]), remote_task, _record_request(existing), previous=existing
        )
        record["idempotency_key"] = existing["idempotency_key"]
        self._repository.save_parent(record)
        return record

    def reconcile(self, parent_task_id: str) -> dict[str, object]:
        existing = self._require_parent(parent_task_id)
        remote_task = self._policy_client.get(str(existing["remote_task_id"]))
        if remote_task is None:
            return existing
        record = _parent_record(
            str(existing["task_id"]), remote_task, _record_request(existing), previous=existing
        )
        record["idempotency_key"] = existing["idempotency_key"]
        record["last_reconciled_at"] = _utc_now()
        self._repository.save_parent(record)
        return record

    def get(self, task_id: str) -> dict[str, object] | None:
        return self._repository.get_parent(task_id)

    def _create_parent(
        self, request: PolicyTaskRequest, *, related_parent_task_id: str | None = None
    ) -> dict[str, object]:
        parent_id = str(uuid4())
        remote_id = str(uuid4())
        remote_task = self._policy_client.submit(request, remote_id)
        record = _parent_record(parent_id, remote_task, request)
        if related_parent_task_id:
            record["related_parent_task_id"] = related_parent_task_id
        self._repository.save_parent(record)
        return record

    def _create_revision(
        self, request: PolicyTaskRequest, existing: dict[str, object]
    ) -> dict[str, object]:
        return self._create_parent(request, related_parent_task_id=str(existing["task_id"]))

    def _require_parent(self, task_id: str) -> dict[str, object]:
        existing = self._repository.get_parent(task_id)
        if existing is None:
            raise LookupError(task_id)
        return existing


def _validated_a2a_task(payload: object) -> dict[str, object]:
    if not isinstance(payload, dict) or not isinstance(payload.get("id"), str):
        raise TypeError("invalid A2A task response")
    return dict(payload)


def _tool_unavailable_task(remote_task_id: str, context_id: str) -> dict[str, object]:
    artifact = {
        "schema_version": POLICY_TASK_SCHEMA_VERSION,
        "generation_path": "rag_answer",
        "business_status": "tool_unavailable",
        "answer": None,
        "message": "政策 Agent 当前不可用。",
        "claims": [],
        "source_snapshot": [],
        "retrieval_mode": None,
    }
    return {
        "id": remote_task_id,
        "contextId": context_id,
        "status": {"state": "TASK_STATE_FAILED"},
        "artifacts": [
            {
                "artifactId": str(uuid4()),
                "name": POLICY_TASK_SCHEMA_VERSION,
                "parts": [{"data": artifact}],
            }
        ],
        "metadata": {"businessStatus": "tool_unavailable", "generationPath": "rag_answer"},
    }


def _parent_record(
    parent_id: str,
    remote_task: dict[str, object],
    request: PolicyTaskRequest,
    *,
    previous: dict[str, object] | None = None,
) -> dict[str, object]:
    status = dict(remote_task.get("status", {})).get("state")
    a2a_status = {
        "TASK_STATE_COMPLETED": "completed",
        "TASK_STATE_INPUT_REQUIRED": "input-required",
        "TASK_STATE_CANCELED": "cancelled",
        "TASK_STATE_FAILED": "failed",
    }.get(status, "failed")
    metadata = dict(remote_task.get("metadata", {}))
    artifact = _artifact_from_remote(remote_task)
    history = list(previous.get("artifact_history", [])) if previous else []
    if previous:
        history.append(dict(previous["artifact"]))
    return {
        "task_id": parent_id,
        "context_id": request.session_id,
        "artifact_id": str(uuid4()),
        "a2a_status": a2a_status,
        "business_status": str(metadata.get("businessStatus", "tool_unavailable")),
        "artifact": artifact,
        "remote_task_id": str(remote_task["id"]),
        "remote_context_id": str(remote_task.get("contextId", request.session_id)),
        "idempotency_key": request.idempotency_key,
        "request": request.to_dict(),
        "artifact_history": history,
    }


def _artifact_from_remote(remote_task: dict[str, object]) -> dict[str, object]:
    artifacts = remote_task.get("artifacts")
    if not isinstance(artifacts, list) or not artifacts or not isinstance(artifacts[0], dict):
        return {}
    parts = artifacts[0].get("parts")
    if not isinstance(parts, list) or not parts or not isinstance(parts[0], dict):
        return {}
    data = parts[0].get("data")
    return dict(data) if isinstance(data, dict) else {}


def _record_request(record: dict[str, object]) -> PolicyTaskRequest:
    return PolicyTaskRequest.from_dict(record["request"])


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def coordinator_a2a_task(record: dict[str, object]) -> dict[str, object]:
    """Render the parent task while preserving the remote identity in metadata."""

    task = a2a_task_dict(record)
    metadata = dict(task["metadata"])
    metadata.update(
        {
            "remoteTaskId": record["remote_task_id"],
            "remoteContextId": record["remote_context_id"],
            "idempotencyKey": record["idempotency_key"],
        }
    )
    if record.get("last_reconciled_at"):
        metadata["lastReconciledAt"] = record["last_reconciled_at"]
    task["metadata"] = metadata
    return task
