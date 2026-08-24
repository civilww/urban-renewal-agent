"""Optional OpenAI-compatible chat adapter; credentials stay in local environment configuration."""

from __future__ import annotations

import json
from dataclasses import dataclass
from os import getenv
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from urban_renewal_agent.config import load_local_dotenv


class AnswerGenerationUnavailable(RuntimeError):
    """Raised when no compatible model is configured or its response cannot be used."""


@dataclass(frozen=True)
class OpenAICompatibleSettings:
    """Local-only configuration shared by compatible chat-completion providers."""

    api_key: str
    base_url: str
    model: str

    @classmethod
    def from_environment(cls) -> OpenAICompatibleSettings:
        """Read local settings without logging the API key or sending any request."""

        load_local_dotenv()
        return cls(
            api_key=getenv("LLM_API_KEY", ""),
            base_url=getenv("LLM_BASE_URL", "https://api.openai.com/v1"),
            model=getenv("LLM_MODEL", ""),
        )

    @property
    def is_configured(self) -> bool:
        """Return whether a complete provider configuration exists before network I/O."""

        return bool(self.api_key and self.base_url and self.model)


class OpenAICompatibleAnswerGenerator:
    """Call one configured chat-completions endpoint; callers still validate every returned citation."""

    def __init__(self, settings: OpenAICompatibleSettings, *, timeout_seconds: int = 45) -> None:
        self._settings = settings
        self._timeout_seconds = timeout_seconds

    def generate(self, prompt: str) -> str:
        """Send a source-only prompt to a configured provider and return its raw text response."""

        if not self._settings.is_configured:
            raise AnswerGenerationUnavailable("LLM_API_KEY, LLM_BASE_URL, and LLM_MODEL must be configured")
        body = json.dumps(
            {
                "model": self._settings.model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0,
            },
            ensure_ascii=False,
        ).encode("utf-8")
        request = Request(
            self._settings.base_url.rstrip("/") + "/chat/completions",
            data=body,
            headers={
                "Authorization": f"Bearer {self._settings.api_key}",
                "Content-Type": "application/json; charset=utf-8",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=self._timeout_seconds) as response:
                payload: dict[str, Any] = json.loads(response.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as error:
            raise AnswerGenerationUnavailable("compatible LLM request failed") from error
        try:
            content = payload["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as error:
            raise AnswerGenerationUnavailable("compatible LLM response had no message content") from error
        if not isinstance(content, str) or not content.strip():
            raise AnswerGenerationUnavailable("compatible LLM response content was empty")
        return content
