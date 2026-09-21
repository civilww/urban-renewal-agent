"""HTTP-only adapter from the Agent policy-tool contract to the existing RAG API."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

from urban_renewal_agent.agent.domain.models import PolicyQueryInput, PolicyQueryResult

UrlOpener = Callable[..., Any]


class HttpPolicyQueryAdapter:
    """Call the public RAG `/answer` endpoint without importing its internal services."""

    def __init__(
        self,
        base_url: str,
        *,
        timeout_seconds: float = 15.0,
        opener: UrlOpener = urlopen,
    ) -> None:
        parsed = urlparse(base_url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("RAG API base URL must be an absolute HTTP(S) URL")
        if timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")
        self._base_url = base_url.rstrip("/")
        self._timeout_seconds = timeout_seconds
        self._opener = opener

    def query(self, request: PolicyQueryInput) -> PolicyQueryResult:
        """Translate one whitelisted policy query into its normalized public result."""

        url = f"{self._base_url}/answer?{urlencode(_query_params(request))}"
        try:
            with self._opener(Request(url, headers={"Accept": "application/json"}), timeout=self._timeout_seconds) as response:
                status = int(getattr(response, "status", 200))
                if not 200 <= status < 300:
                    return PolicyQueryResult(
                        execution_status="tool_unavailable",
                        retryable=False,
                        message="政策 RAG 服务返回了不可用状态。",
                        diagnostics={"http_status": status},
                    )
                raw_body = response.read()
        except (HTTPError, OSError, TimeoutError, URLError) as error:
            return PolicyQueryResult(
                execution_status="tool_unavailable",
                retryable=False,
                message="政策 RAG 服务当前不可用。",
                diagnostics={"error_type": type(error).__name__},
            )
        try:
            payload = json.loads(raw_body.decode("utf-8"))
            return _to_policy_result(payload)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError, TypeError):
            return PolicyQueryResult(
                execution_status="invalid_response",
                retryable=False,
                message="政策 RAG 服务返回了无效响应。",
            )


def _query_params(request: PolicyQueryInput) -> dict[str, str | int]:
    return {"query": request.query, "city": request.city, "limit": request.limit}


def _to_policy_result(payload: object) -> PolicyQueryResult:
    if not isinstance(payload, dict):
        raise TypeError("RAG response must be an object")
    status = payload.get("status")
    if status not in {
        "grounded",
        "clarification_needed",
        "insufficient_evidence",
        "model_unavailable",
        "citation_validation_failed",
    }:
        raise ValueError("RAG response has an unsupported status")
    answer = payload.get("answer")
    message = payload.get("message")
    retrieval_mode = payload.get("retrieval_mode")
    citations = payload.get("citations")
    if not isinstance(answer, str) or not isinstance(message, str):
        raise TypeError("RAG response answer and message must be strings")
    if retrieval_mode is not None and not isinstance(retrieval_mode, str):
        raise TypeError("RAG response retrieval_mode must be a string or null")
    if not isinstance(citations, list) or not all(isinstance(card, dict) for card in citations):
        raise TypeError("RAG response citations must be a list of objects")
    snapshots = tuple(dict(card) for card in citations)
    return PolicyQueryResult(
        execution_status="completed",
        retryable=False,
        business_status=status,
        answer=answer,
        message=message,
        retrieval_mode=retrieval_mode,
        citations=snapshots,
        source_snapshot=snapshots,
    )
