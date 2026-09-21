from __future__ import annotations

from pathlib import Path

import pytest

from urban_renewal_agent.application.lora_experiment import (
    LoRAExperimentConfig,
    build_experiment_manifest,
    prepare_sft_records,
    require_training_ready,
)
from urban_renewal_agent.application.policy_training_data import load_policy_training_examples

DATASET = Path("data/training/policy_training_examples.jsonl")


def test_prepared_records_are_deterministic_and_contain_no_source_content() -> None:
    examples = load_policy_training_examples(DATASET)

    records = prepare_sft_records(examples)

    assert [record.split for record in records] == ["train", "train", "development", "test"]
    assert "c92804e535b529" in records[0].messages[1]["content"]
    assert "公共服务设施如何配置" in records[0].messages[1]["content"]
    assert "证据原文" not in records[0].messages[1]["content"]
    assert "chain_of_thought" not in str(records)


def test_seed_dataset_dry_run_is_auditable_but_not_training_ready() -> None:
    examples = load_policy_training_examples(DATASET)
    config = LoRAExperimentConfig("Qwen/Qwen3-4B", "policy-action-lora-v1")

    first = build_experiment_manifest(DATASET, examples, config, mode="dry_run")
    second = build_experiment_manifest(DATASET, examples, config, mode="dry_run")

    assert first == second
    assert first["training_library_status"] == "not_loaded"
    assert first["training_ready"] is False
    assert first["split_counts"] == {"train": 2, "development": 1, "test": 1}
    with pytest.raises(ValueError, match="below the F1 minimum"):
        require_training_ready(first)
