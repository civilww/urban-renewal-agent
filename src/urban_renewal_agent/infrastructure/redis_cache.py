"""Redis cache adapter for repeatable RAG responses."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any, Protocol


class RedisClient(Protocol):
    def get(self, name: str) -> bytes | str | None: ...

    def setex(self, name: str, time: int, value: str) -> Any: ...


class QueryCache:
    """Cache only derived answers. MySQL remains the source of truth."""

    def __init__(self, client: RedisClient, *, prefix: str = "ura:answer", ttl_seconds: int = 21_600):
        if ttl_seconds < 1:
            raise ValueError("ttl_seconds must be positive")
        self._client = client
        self._prefix = prefix
        self._ttl_seconds = ttl_seconds

    def get(self, request: Mapping[str, Any]) -> dict[str, Any] | None:
        raw_value = self._client.get(self._key(request))
        if raw_value is None:
            return None
        if isinstance(raw_value, bytes):
            raw_value = raw_value.decode("utf-8")
        return json.loads(raw_value)

    def set(self, request: Mapping[str, Any], response: Mapping[str, Any]) -> None:
        payload = json.dumps(response, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        self._client.setex(self._key(request), self._ttl_seconds, payload)

    def _key(self, request: Mapping[str, Any]) -> str:
        serialized = json.dumps(request, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        digest = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
        return f"{self._prefix}:{digest}"
