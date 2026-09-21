from __future__ import annotations

from pathlib import Path

import pytest

from urban_renewal_agent.application.lora_experiment import LoRAExperimentConfig, SftRecord
from urban_renewal_agent.application.lora_training import (
    _record_text,
    _training_arguments_kwargs,
    run_lora_sft,
)


def test_record_text_preserves_only_the_prepared_messages() -> None:
    record = SftRecord(
        "record-001",
        "train",
        (
            {"role": "system", "content": "约束"},
            {"role": "user", "content": "问题"},
            {"role": "assistant", "content": '{"action":"clarify"}'},
        ),
    )

    assert _record_text(record) == (
        '<|system|>\n约束\n<|user|>\n问题\n<|assistant|>\n{"action":"clarify"}'
    )


def test_training_arguments_support_old_and_new_transformers_names(tmp_path: Path) -> None:
    class NewArguments:
        def __init__(self, *, eval_strategy: str) -> None: ...

    class OldArguments:
        def __init__(self, *, evaluation_strategy: str) -> None: ...

    assert _training_arguments_kwargs(NewArguments, tmp_path, 17)["eval_strategy"] == "epoch"
    assert _training_arguments_kwargs(OldArguments, tmp_path, 17)["evaluation_strategy"] == "epoch"


def test_existing_output_is_rejected_before_loading_training_dependencies(tmp_path: Path) -> None:
    output = tmp_path / "adapter"
    output.mkdir()
    records = (_record("train"), _record("development"))

    with pytest.raises(FileExistsError, match="already exists"):
        run_lora_sft(records, LoRAExperimentConfig("base", "adapter"), output)


def _record(split: str) -> SftRecord:
    return SftRecord("record-" + split, split, ({"role": "user", "content": "test"},))
