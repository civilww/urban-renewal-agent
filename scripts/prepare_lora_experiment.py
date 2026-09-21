"""Prepare a safe F1 LoRA experiment manifest; default mode never loads a model."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from urban_renewal_agent.application.lora_experiment import (
    LoRAExperimentConfig,
    build_experiment_manifest,
    prepare_sft_records,
    require_training_ready,
)
from urban_renewal_agent.application.lora_training import run_lora_sft
from urban_renewal_agent.application.policy_training_data import load_policy_training_examples


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dataset", type=Path, default=Path("data/training/policy_training_examples.jsonl")
    )
    parser.add_argument("--base-model-id", default="Qwen/Qwen3-4B")
    parser.add_argument("--adapter-id", default="policy-action-lora-v1")
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--output-dir", type=Path, help="new adapter directory for --run-training")
    parser.add_argument("--run-training", action="store_true")
    args = parser.parse_args()

    examples = load_policy_training_examples(args.dataset)
    config = LoRAExperimentConfig(args.base_model_id, args.adapter_id)
    mode = "training_requested" if args.run_training else "dry_run"
    manifest = build_experiment_manifest(args.dataset, examples, config, mode=mode)
    if args.run_training:
        require_training_ready(manifest)
        if args.output_dir is None:
            parser.error("--output-dir is required with --run-training")
        manifest["training"] = run_lora_sft(prepare_sft_records(examples), config, args.output_dir)
    if args.manifest:
        args.manifest.parent.mkdir(parents=True, exist_ok=True)
        args.manifest.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    print(json.dumps(manifest, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
