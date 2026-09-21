from __future__ import annotations

import pytest

from urban_renewal_agent.infrastructure.policy_decision_adapters import (
    LocalPeftPolicyDecisionModel,
    OpenAICompatiblePolicyDecisionModel,
)
from urban_renewal_agent.multi_agent.api import _build_policy_decision_model


def test_factory_selects_local_peft_only_when_explicitly_requested(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("M1_POLICY_MODEL_PROVIDER", "local_peft")
    monkeypatch.setenv("M1_POLICY_LOCAL_ADAPTER_DIR", "artifacts/adapters/policy-action-lora-v1")

    model = _build_policy_decision_model()

    assert isinstance(model, LocalPeftPolicyDecisionModel)


def test_factory_preserves_openai_compatible_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("M1_POLICY_MODEL_PROVIDER", raising=False)

    model = _build_policy_decision_model()

    assert isinstance(model, OpenAICompatiblePolicyDecisionModel)


def test_factory_rejects_unknown_model_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("M1_POLICY_MODEL_PROVIDER", "unsupported")

    with pytest.raises(RuntimeError, match="M1_POLICY_MODEL_PROVIDER"):
        _build_policy_decision_model()
