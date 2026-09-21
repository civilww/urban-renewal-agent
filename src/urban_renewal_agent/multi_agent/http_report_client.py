"""Narrow authenticated HTTP client used by Coordinator to call Report Agent."""

from __future__ import annotations

import json
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from urban_renewal_agent.multi_agent.contracts import A2A_PROTOCOL_VERSION
from urban_renewal_agent.multi_agent.report_contracts import ReportTaskRequest


@dataclass(frozen=True)
class HttpReportAgentClient:
    """Call only Report Agent's local A2A REST submit endpoint."""

    base_url: str
    shared_token: str
    timeout_seconds: float = 15.0

    def submit(self, request: ReportTaskRequest) -> dict[str, object]:
        body = {"message": {"role": "ROLE_USER", "parts": [{"data": request.to_dict()}]}}
        http_request = Request(
            f"{self.base_url.rstrip('/')}/message:send",
            data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.shared_token}",
                "A2A-Version": A2A_PROTOCOL_VERSION,
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(http_request, timeout=self.timeout_seconds) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (
            HTTPError,
            URLError,
            OSError,
            TimeoutError,
            UnicodeDecodeError,
            json.JSONDecodeError,
        ) as error:
            raise RuntimeError("Report Agent is unavailable") from error
        if not isinstance(payload, dict) or not isinstance(payload.get("id"), str):
            raise TypeError("Report Agent returned an invalid A2A task")
        return dict(payload)
