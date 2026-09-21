"""Non-secret readiness checks for the remaining real A2A/PPT milestones."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from urban_renewal_agent.application.lora_experiment import (
    LoRAExperimentConfig,
    build_experiment_manifest,
)
from urban_renewal_agent.application.policy_training_data import load_policy_training_examples


@dataclass(frozen=True)
class RealChainReadiness:
    """Boolean-only status; no secret values are ever retained or rendered."""

    a2a_token_configured: bool
    policy_model_configured: bool
    training_ready: bool
    missing_model_variables: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "a2a_token_configured": self.a2a_token_configured,
            "policy_model_configured": self.policy_model_configured,
            "training_ready": self.training_ready,
            "missing_model_variables": list(self.missing_model_variables),
        }


def inspect_real_chain_readiness(
    environ: Mapping[str, str], dataset_path: Path
) -> RealChainReadiness:
    """Check only whether required names are set, plus reviewed data sufficiency."""

    examples = load_policy_training_examples(dataset_path)
    manifest = build_experiment_manifest(
        dataset_path,
        examples,
        LoRAExperimentConfig("preflight-base", "preflight-adapter"),
        mode="dry_run",
    )
    provider = environ.get("M1_POLICY_MODEL_PROVIDER", "openai_compatible").strip()
    if provider == "local_peft":
        model_names = ("M1_POLICY_LOCAL_ADAPTER_DIR",)
    elif provider == "openai_compatible":
        model_names = (
            "M1_POLICY_MODEL_API_KEY",
            "M1_POLICY_MODEL_BASE_URL",
            "M1_POLICY_MODEL_ID",
            "M1_POLICY_MODEL_ADAPTER_ID",
        )
    else:
        model_names = ("M1_POLICY_MODEL_PROVIDER",)
    missing = tuple(name for name in model_names if not environ.get(name, "").strip())
    return RealChainReadiness(
        a2a_token_configured=bool(environ.get("CITYAGENT_A2A_SHARED_TOKEN", "").strip()),
        policy_model_configured=not missing,
        training_ready=manifest["training_ready"] is True,
        missing_model_variables=missing,
    )
