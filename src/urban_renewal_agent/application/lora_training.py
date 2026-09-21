"""Explicit, offline LoRA SFT execution behind lazy optional dependencies."""

from __future__ import annotations

import inspect
import json
from pathlib import Path
from typing import Any

from urban_renewal_agent.application.lora_experiment import LoRAExperimentConfig, SftRecord


def run_lora_sft(
    records: tuple[SftRecord, ...], config: LoRAExperimentConfig, output_dir: Path
) -> dict[str, object]:
    """Train and save one adapter only after the caller passed all safety gates.

    Imports happen here rather than at application startup, so preflight and API
    paths do not download a base model or initialize accelerator libraries.
    """

    if output_dir.exists():
        raise FileExistsError(f"LoRA output directory already exists: {output_dir}")
    train_records = tuple(record for record in records if record.split == "train")
    development_records = tuple(record for record in records if record.split == "development")
    if not train_records or not development_records:
        raise ValueError("LoRA training requires non-empty train and development splits")
    (
        Dataset,
        get_peft_model,
        LoraConfig,
        AutoModelForCausalLM,
        AutoTokenizer,
        Trainer,
        TrainingArguments,
    ) = _load_training_dependencies()
    output_dir.mkdir(parents=True, exist_ok=False)
    try:
        tokenizer = AutoTokenizer.from_pretrained(config.base_model_id)
        if tokenizer.pad_token is None:
            tokenizer.pad_token = tokenizer.eos_token
        model_kwargs: dict[str, object] = {}
        if config.qlora:
            model_kwargs.update(_qlora_model_kwargs())
        model = AutoModelForCausalLM.from_pretrained(config.base_model_id, **model_kwargs)
        model = get_peft_model(
            model,
            LoraConfig(
                r=config.rank,
                lora_alpha=config.alpha,
                lora_dropout=config.dropout,
                bias="none",
                task_type="CAUSAL_LM",
                target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
            ),
        )
        train_data = Dataset.from_dict({"text": [_record_text(record) for record in train_records]})
        development_data = Dataset.from_dict(
            {"text": [_record_text(record) for record in development_records]}
        )

        def tokenize(batch: dict[str, list[str]]) -> dict[str, list[list[int]]]:
            encoded = tokenizer(batch["text"], truncation=True, max_length=2048)
            encoded["labels"] = [list(ids) for ids in encoded["input_ids"]]
            return encoded

        training_arguments = TrainingArguments(
            **_training_arguments_kwargs(TrainingArguments, output_dir, config.seed)
        )
        trainer = Trainer(
            model=model,
            args=training_arguments,
            train_dataset=train_data.map(tokenize, batched=True, remove_columns=["text"]),
            eval_dataset=development_data.map(tokenize, batched=True, remove_columns=["text"]),
            tokenizer=tokenizer,
        )
        training_result = trainer.train()
        development_metrics = {
            name: float(value)
            for name, value in trainer.evaluate().items()
            if isinstance(value, (int, float)) and not isinstance(value, bool)
        }
        model.save_pretrained(output_dir)
        tokenizer.save_pretrained(output_dir)
        metadata = {
            "base_model_id": config.base_model_id,
            "adapter_id": config.adapter_id,
            "adapter_dir": str(output_dir),
            "qlora": config.qlora,
            "train_examples": len(train_records),
            "development_examples": len(development_records),
            "test_examples_excluded": sum(record.split == "test" for record in records),
            "training_steps": int(training_result.global_step),
            "training_loss": float(training_result.training_loss),
            "development_metrics": development_metrics,
            "hardware": {"device": str(getattr(model, "device", "unknown"))},
        }
        (output_dir / "cityagent-training-metadata.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        return metadata
    except Exception:
        if output_dir.exists() and not any(output_dir.iterdir()):
            output_dir.rmdir()
        raise


def _record_text(record: SftRecord) -> str:
    return "\n".join(f"<|{message['role']}|>\n{message['content']}" for message in record.messages)


def _training_arguments_kwargs(
    training_arguments: type[Any], output_dir: Path, seed: int
) -> dict[str, object]:
    kwargs: dict[str, object] = {
        "output_dir": str(output_dir),
        "seed": seed,
        "num_train_epochs": 3,
        "per_device_train_batch_size": 1,
        "per_device_eval_batch_size": 1,
        "gradient_accumulation_steps": 8,
        "learning_rate": 2e-4,
        "logging_steps": 1,
        "save_strategy": "no",
        "report_to": [],
    }
    strategy_name = (
        "eval_strategy"
        if "eval_strategy" in inspect.signature(training_arguments).parameters
        else "evaluation_strategy"
    )
    kwargs[strategy_name] = "epoch"
    return kwargs


def _qlora_model_kwargs() -> dict[str, object]:
    try:
        from transformers import BitsAndBytesConfig
    except ImportError as error:
        raise RuntimeError("QLoRA requires transformers bitsandbytes support") from error
    return {
        "quantization_config": BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
        ),
        "device_map": "auto",
    }


def _load_training_dependencies() -> tuple[Any, Any, Any, Any, Any, Any, Any]:
    try:
        from datasets import Dataset
        from peft import LoraConfig, get_peft_model
        from transformers import AutoModelForCausalLM, AutoTokenizer, Trainer, TrainingArguments
    except ImportError as error:
        raise RuntimeError(
            "LoRA training dependencies are unavailable; install the project's training extra first"
        ) from error
    return (
        Dataset,
        get_peft_model,
        LoraConfig,
        AutoModelForCausalLM,
        AutoTokenizer,
        Trainer,
        TrainingArguments,
    )
