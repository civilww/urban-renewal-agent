from __future__ import annotations

from pathlib import Path

from urban_renewal_agent.application.real_chain_preflight import inspect_real_chain_readiness

DATASET = Path("data/training/policy_training_examples.jsonl")


def test_preflight_recognizes_local_peft_without_requesting_remote_credentials() -> None:
    result = inspect_real_chain_readiness(
        {
            "M1_POLICY_MODEL_PROVIDER": "local_peft",
            "M1_POLICY_LOCAL_ADAPTER_DIR": "/opt/policy-adapters/policy-action-lora-v1",
        },
        DATASET,
    )

    assert result.policy_model_configured is True
    assert result.missing_model_variables == ()


def test_preflight_names_the_missing_local_adapter_directory() -> None:
    result = inspect_real_chain_readiness({"M1_POLICY_MODEL_PROVIDER": "local_peft"}, DATASET)

    assert result.policy_model_configured is False
    assert result.missing_model_variables == ("M1_POLICY_LOCAL_ADAPTER_DIR",)
