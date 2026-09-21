"""Pure F1 SFT preparation and experiment-manifest contracts.

This module never imports a model, a GPU library, or a trainer.  Its only job is
to make reviewed F0 examples reproducible inputs for an explicitly requested
offline LoRA job.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path

from urban_renewal_agent.domain.policy_training_models import PolicyTrainingExample

EXPERIMENT_SCHEMA_VERSION = "cityagent.lora-experiment.v1"
ACTION_SCHEMA_VERSION = "cityagent.policy-action.v1"
MINIMUM_SPLIT_COUNTS = {"train": 32, "development": 8, "test": 8}


@dataclass(frozen=True)
class LoRAExperimentConfig:
    """Frozen, JSON-serializable knobs for an eventual offline SFT run."""

    base_model_id: str
    adapter_id: str
    seed: int = 17
    rank: int = 8
    alpha: int = 16
    dropout: float = 0.05
    qlora: bool = False

    def __post_init__(self) -> None:
        if not self.base_model_id.strip() or not self.adapter_id.strip():
            raise ValueError("base_model_id and adapter_id must be non-empty")
        if self.seed < 0 or self.rank < 1 or self.alpha < 1 or not 0 <= self.dropout < 1:
            raise ValueError("invalid LoRA experiment configuration")


@dataclass(frozen=True)
class SftRecord:
    """One public, source-identity-only chat record for a policy-action model."""

    id: str
    split: str
    messages: tuple[dict[str, str], ...]

    def to_dict(self) -> dict[str, object]:
        return {"id": self.id, "split": self.split, "messages": list(self.messages)}


def prepare_sft_records(examples: tuple[PolicyTrainingExample, ...]) -> tuple[SftRecord, ...]:
    """Convert reviewed examples into fixed action-only SFT conversations."""

    records: list[SftRecord] = []
    for example in examples:
        prompt = {
            "schema_version": ACTION_SCHEMA_VERSION,
            "question": example.input["question"],
            "city": example.input["city"],
            "allowed_tools": example.input["allowed_tools"],
            "source_snapshot": [
                {"evidence_id": row["evidence_id"], "file_hash": row["file_hash"]}
                for row in example.source_snapshot
            ],
        }
        target = {
            "action": example.expected["action"],
            "arguments": example.expected.get("arguments", {}),
            "claims": example.expected.get("claims", []),
        }
        records.append(
            SftRecord(
                id=example.id,
                split=example.split,
                messages=(
                    {
                        "role": "system",
                        "content": "只输出 cityagent.policy-action.v1 JSON；不得输出推理过程或政策记忆。",
                    },
                    {
                        "role": "user",
                        "content": json.dumps(prompt, ensure_ascii=False, sort_keys=True),
                    },
                    {
                        "role": "assistant",
                        "content": json.dumps(target, ensure_ascii=False, sort_keys=True),
                    },
                ),
            )
        )
    return tuple(records)


def build_experiment_manifest(
    dataset_path: Path,
    examples: tuple[PolicyTrainingExample, ...],
    config: LoRAExperimentConfig,
    *,
    mode: str,
) -> dict[str, object]:
    """Create a stable, non-claiming audit record for dry-run or training."""

    records = prepare_sft_records(examples)
    split_counts = {
        split: sum(record.split == split for record in records) for split in MINIMUM_SPLIT_COUNTS
    }
    return {
        "schema_version": EXPERIMENT_SCHEMA_VERSION,
        "mode": mode,
        "dataset_sha256": _sha256_file(dataset_path),
        "record_sha256": _sha256_json([record.to_dict() for record in records]),
        "split_counts": split_counts,
        "minimum_split_counts": MINIMUM_SPLIT_COUNTS,
        "training_ready": all(
            split_counts[split] >= minimum for split, minimum in MINIMUM_SPLIT_COUNTS.items()
        ),
        "lora": asdict(config),
        "training_library_status": "not_loaded" if mode == "dry_run" else "requested",
    }


def require_training_ready(manifest: dict[str, object]) -> None:
    """Reject undersized data before any trainer or model library is loaded."""

    if manifest.get("training_ready") is not True:
        raise ValueError("reviewed train/development/test split counts are below the F1 minimum")


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _sha256_json(value: object) -> str:
    return hashlib.sha256(
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
