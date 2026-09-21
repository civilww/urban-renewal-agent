"""Adapters for the isolated F2 pure-evidence decision seam."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from os import getenv
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

from urban_renewal_agent.config import load_local_dotenv
from urban_renewal_agent.domain.policy_decision_models import (
    PolicyDecisionRequest,
    PolicyEvidence,
    PolicyEvidenceResult,
    PolicyModelResponse,
)

UrlOpener = Callable[..., Any]


class PolicyDecisionUnavailable(RuntimeError):
    """A configured policy-decision provider was unavailable or malformed."""


class HttpPolicyEvidenceQuery:
    """Read one fixed `/hybrid-search` response without invoking legacy `/answer`."""

    def __init__(
        self, base_url: str, *, timeout_seconds: float = 15.0, opener: UrlOpener = urlopen
    ) -> None:
        parsed = urlparse(base_url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("RAG API base URL must be an absolute HTTP(S) URL")
        if timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")
        self._base_url = base_url.rstrip("/")
        self._timeout_seconds = timeout_seconds
        self._opener = opener

    def search(self, request: PolicyDecisionRequest) -> PolicyEvidenceResult:
        """Return conservative evidence states; malformed remote data is tool_unavailable."""

        url = f"{self._base_url}/hybrid-search?{urlencode({'query': request.query, 'city': request.city, 'limit': 5})}"
        try:
            with self._opener(
                Request(url, headers={"Accept": "application/json"}), timeout=self._timeout_seconds
            ) as response:
                status = int(getattr(response, "status", 200))
                if not 200 <= status < 300:
                    return _tool_unavailable("政策证据服务返回不可用状态。")
                payload = json.loads(response.read().decode("utf-8"))
            return _evidence_result(payload)
        except (
            HTTPError,
            URLError,
            OSError,
            TimeoutError,
            UnicodeDecodeError,
            json.JSONDecodeError,
        ):
            return _tool_unavailable("政策证据服务当前不可用。")
        except (TypeError, ValueError):
            return _tool_unavailable("政策证据服务返回无效响应。")


@dataclass(frozen=True)
class PolicyDecisionModelSettings:
    """Dedicated local-only configuration; never reuse the legacy RAG LLM variables."""

    api_key: str
    base_url: str
    model_id: str
    adapter_id: str

    @classmethod
    def from_environment(cls) -> PolicyDecisionModelSettings:
        load_local_dotenv()
        return cls(
            api_key=getenv("M1_POLICY_MODEL_API_KEY", ""),
            base_url=getenv("M1_POLICY_MODEL_BASE_URL", ""),
            model_id=getenv("M1_POLICY_MODEL_ID", "deepseek-flash"),
            adapter_id=getenv("M1_POLICY_MODEL_ADAPTER_ID", "base"),
        )

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key and self.base_url and self.model_id and self.adapter_id)


class OpenAICompatiblePolicyDecisionModel:
    """Make one explicit compatible chat request and retain only safe usage metadata."""

    def __init__(
        self,
        settings: PolicyDecisionModelSettings,
        *,
        timeout_seconds: float = 45.0,
        opener: UrlOpener = urlopen,
    ) -> None:
        if timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")
        self._settings = settings
        self._timeout_seconds = timeout_seconds
        self._opener = opener

    def generate(self, prompt: str) -> PolicyModelResponse:
        """Call only when dedicated policy-model configuration is present."""

        if not self._settings.is_configured:
            raise PolicyDecisionUnavailable("M1_POLICY_MODEL_* configuration is incomplete")
        body = json.dumps(
            {
                "model": self._settings.model_id,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0,
                "max_tokens": 800,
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
            with self._opener(request, timeout=self._timeout_seconds) as response:
                payload: dict[str, Any] = json.loads(response.read().decode("utf-8"))
        except (
            HTTPError,
            URLError,
            OSError,
            TimeoutError,
            UnicodeDecodeError,
            json.JSONDecodeError,
        ) as error:
            raise PolicyDecisionUnavailable("policy decision model request failed") from error
        try:
            content = payload["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as error:
            raise PolicyDecisionUnavailable(
                "policy decision response had no message content"
            ) from error
        if not isinstance(content, str) or not content.strip():
            raise PolicyDecisionUnavailable("policy decision response content was empty")
        usage = payload.get("usage")
        return PolicyModelResponse(
            text=content,
            model_id=self._settings.model_id,
            adapter_id=self._settings.adapter_id,
            input_tokens=_usage_value(usage, "prompt_tokens"),
            output_tokens=_usage_value(usage, "completion_tokens"),
        )


def _evidence_result(payload: object) -> PolicyEvidenceResult:
    if not isinstance(payload, dict):
        raise TypeError("hybrid response must be an object")
    message = payload.get("message")
    mode = payload.get("retrieval_mode")
    matches = payload.get("matches")
    if not isinstance(message, str) or not isinstance(mode, str) or not isinstance(matches, list):
        raise TypeError("hybrid response fields are invalid")
    if payload.get("clarification_needed") is True:
        return PolicyEvidenceResult("clarification_needed", message, (), mode)
    evidence = tuple(_evidence_from_match(match) for match in matches)
    if not evidence:
        return PolicyEvidenceResult("insufficient_evidence", message, (), mode)
    return PolicyEvidenceResult("grounded", message, evidence, mode)


def _evidence_from_match(value: object) -> PolicyEvidence:
    if not isinstance(value, dict) or not isinstance(value.get("evidence"), dict):
        raise TypeError("hybrid match must contain an evidence object")
    card = value["evidence"]
    evidence_id, title, content, file_hash = (
        card.get("chunk_id"),
        card.get("title"),
        card.get("content"),
        card.get("file_hash"),
    )
    if not all(
        isinstance(item, str) and item.strip() for item in (evidence_id, title, content, file_hash)
    ):
        raise TypeError("hybrid evidence card is incomplete")
    return PolicyEvidence(evidence_id.strip(), title.strip(), content.strip(), file_hash.strip())


def _tool_unavailable(message: str) -> PolicyEvidenceResult:
    return PolicyEvidenceResult("tool_unavailable", message, (), None)


def _usage_value(value: object, key: str) -> int | None:
    if not isinstance(value, dict):
        return None
    candidate = value.get(key)
    return candidate if isinstance(candidate, int) and candidate >= 0 else None


@dataclass(frozen=True)
class LocalPeftPolicyDecisionModelSettings:
    """Explicit local adapter location; this mode never falls back to remote weights."""

    adapter_dir: Path | None

    @classmethod
    def from_environment(cls) -> LocalPeftPolicyDecisionModelSettings:
        load_local_dotenv()
        value = getenv("M1_POLICY_LOCAL_ADAPTER_DIR", "").strip()
        return cls(Path(value) if value else None)


@dataclass(frozen=True)
class LocalPeftRuntime:
    """Lazy-loaded local inference dependencies, kept behind the model adapter seam."""

    model: Any
    tokenizer: Any
    inference_mode: Callable[[], Any]


LocalPeftRuntimeLoader = Callable[[Path, str], LocalPeftRuntime]


class LocalPeftPolicyDecisionModel:
    """Run only a locally available PEFT adapter with auditable training metadata."""

    def __init__(
        self,
        settings: LocalPeftPolicyDecisionModelSettings,
        *,
        runtime_loader: LocalPeftRuntimeLoader | None = None,
    ) -> None:
        self._settings = settings
        self._runtime_loader = runtime_loader or _load_local_peft_runtime

    def generate(self, prompt: str) -> PolicyModelResponse:
        """Generate once without downloading a base model or trusting a configured label."""

        if self._settings.adapter_dir is None:
            raise PolicyDecisionUnavailable("M1_POLICY_LOCAL_ADAPTER_DIR is not configured")
        metadata = _load_local_adapter_metadata(self._settings.adapter_dir)
        runtime = self._runtime_loader(self._settings.adapter_dir, metadata["base_model_id"])
        runtime.model.eval()
        input_ids = runtime.tokenizer.apply_chat_template(
            [{"role": "user", "content": prompt}],
            tokenize=True,
            add_generation_prompt=True,
            return_tensors="pt",
        ).to(runtime.model.device)
        with runtime.inference_mode():
            generated = runtime.model.generate(input_ids, max_new_tokens=800, do_sample=False)
        input_tokens = int(input_ids.shape[-1])
        generated_ids = generated[0][input_tokens:]
        text = runtime.tokenizer.decode(generated_ids, skip_special_tokens=True).strip()
        if not text:
            raise PolicyDecisionUnavailable("local PEFT adapter response content was empty")
        return PolicyModelResponse(
            text=text,
            model_id=metadata["base_model_id"],
            adapter_id=metadata["adapter_id"],
            input_tokens=input_tokens,
            output_tokens=len(generated_ids),
        )


def _load_local_adapter_metadata(adapter_dir: Path) -> dict[str, str]:
    metadata_path = adapter_dir / "cityagent-training-metadata.json"
    try:
        payload = json.loads(metadata_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise PolicyDecisionUnavailable("local PEFT adapter metadata is unavailable or invalid") from error
    if not isinstance(payload, dict):
        raise PolicyDecisionUnavailable("local PEFT adapter metadata must be an object")
    base_model_id = payload.get("base_model_id")
    adapter_id = payload.get("adapter_id")
    normalized_base_model_id = base_model_id.strip() if isinstance(base_model_id, str) else ""
    normalized_adapter_id = adapter_id.strip() if isinstance(adapter_id, str) else ""
    if (
        not normalized_base_model_id
        or not normalized_adapter_id
        or normalized_adapter_id == "base"
    ):
        raise PolicyDecisionUnavailable("local PEFT adapter metadata has no trained adapter identity")
    return {"base_model_id": normalized_base_model_id, "adapter_id": normalized_adapter_id}


def _load_local_peft_runtime(adapter_dir: Path, base_model_id: str) -> LocalPeftRuntime:
    """Load only locally cached base and adapter weights after metadata validation."""

    try:
        import torch
        from peft import PeftModel
        from transformers import AutoModelForCausalLM, AutoTokenizer
    except ImportError as error:
        raise PolicyDecisionUnavailable(
            "local PEFT inference dependencies are unavailable; install the training extra first"
        ) from error
    try:
        tokenizer = AutoTokenizer.from_pretrained(adapter_dir, local_files_only=True)
        base_model = AutoModelForCausalLM.from_pretrained(base_model_id, local_files_only=True)
        model = PeftModel.from_pretrained(base_model, adapter_dir, local_files_only=True)
    except (OSError, ValueError) as error:
        raise PolicyDecisionUnavailable("local PEFT base model or adapter weights are unavailable") from error
    return LocalPeftRuntime(model, tokenizer, torch.inference_mode)
