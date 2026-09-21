from __future__ import annotations

import json
from pathlib import Path

import pytest

from urban_renewal_agent.application import lora_training
from urban_renewal_agent.application.lora_experiment import LoRAExperimentConfig, SftRecord
from urban_renewal_agent.application.lora_training import run_lora_sft


def test_successful_training_records_steps_development_metrics_and_device(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class FakeDataset:
        @classmethod
        def from_dict(cls, values: dict[str, list[str]]) -> FakeDataset:
            return cls()

        def map(self, *args: object, **kwargs: object) -> FakeDataset:
            return self

    class FakeTokenizer:
        pad_token: str | None = None
        eos_token = "<eos>"

        @classmethod
        def from_pretrained(cls, base_model_id: str) -> FakeTokenizer:
            assert base_model_id == "base"
            return cls()

        def __call__(self, texts: list[str], **kwargs: object) -> dict[str, list[list[int]]]:
            return {"input_ids": [[1] for _ in texts]}

        def save_pretrained(self, output_dir: Path) -> None:
            (output_dir / "tokenizer.json").write_text("{}", encoding="utf-8")

    class FakeModel:
        device = "cuda:0"

        def save_pretrained(self, output_dir: Path) -> None:
            (output_dir / "adapter.json").write_text("{}", encoding="utf-8")

    class FakeAutoModel:
        @classmethod
        def from_pretrained(cls, base_model_id: str, **kwargs: object) -> FakeModel:
            assert base_model_id == "base"
            return FakeModel()

    class FakeLoraConfig:
        def __init__(self, **kwargs: object) -> None: ...

    class FakeTrainingArguments:
        def __init__(self, **kwargs: object) -> None: ...

    class FakeTrainer:
        def __init__(self, **kwargs: object) -> None: ...

        def train(self) -> object:
            return type("TrainResult", (), {"global_step": 7, "training_loss": 0.25})()

        def evaluate(self) -> dict[str, float]:
            return {"eval_loss": 0.125, "eval_runtime": 2.0}

    monkeypatch.setattr(
        lora_training,
        "_load_training_dependencies",
        lambda: (
            FakeDataset,
            lambda model, config: model,
            FakeLoraConfig,
            FakeAutoModel,
            FakeTokenizer,
            FakeTrainer,
            FakeTrainingArguments,
        ),
    )

    output_dir = tmp_path / "adapter"
    metadata = run_lora_sft(
        (_record("train"), _record("development"), _record("test")),
        LoRAExperimentConfig("base", "adapter"),
        output_dir,
    )

    assert metadata["training_steps"] == 7
    assert metadata["training_loss"] == 0.25
    assert metadata["development_metrics"] == {"eval_loss": 0.125, "eval_runtime": 2.0}
    assert metadata["hardware"] == {"device": "cuda:0"}
    assert json.loads((output_dir / "cityagent-training-metadata.json").read_text(encoding="utf-8")) == metadata


def _record(split: str) -> SftRecord:
    return SftRecord("record-" + split, split, ({"role": "user", "content": "test"},))
