from __future__ import annotations

from pathlib import Path

from urban_renewal_agent.application.real_chain_preflight import inspect_real_chain_readiness

DATASET = Path("data/training/policy_training_examples.jsonl")


def test_preflight_reports_presence_only_without_secret_values() -> None:
    result = inspect_real_chain_readiness(
        {
            "CITYAGENT_A2A_SHARED_TOKEN": "token-is-never-rendered",
            "M1_POLICY_MODEL_API_KEY": "key-is-never-rendered",
            "M1_POLICY_MODEL_BASE_URL": "https://model.example.test",
            "M1_POLICY_MODEL_ID": "base-model",
            "M1_POLICY_MODEL_ADAPTER_ID": "base",
        },
        DATASET,
    )

    assert result.a2a_token_configured is True
    assert result.policy_model_configured is True
    assert result.training_ready is False
    assert "token-is-never-rendered" not in str(result.to_dict())
    assert "key-is-never-rendered" not in str(result.to_dict())


def test_preflight_names_missing_model_configuration() -> None:
    result = inspect_real_chain_readiness({}, DATASET)

    assert result.a2a_token_configured is False
    assert result.policy_model_configured is False
    assert result.missing_model_variables == (
        "M1_POLICY_MODEL_API_KEY",
        "M1_POLICY_MODEL_BASE_URL",
        "M1_POLICY_MODEL_ID",
        "M1_POLICY_MODEL_ADAPTER_ID",
    )
