"""Validate F0 reviewed policy-Agent examples without model, network, or database access."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from urban_renewal_agent.application.policy_training_data import load_policy_training_examples


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("data/training/policy_training_examples.jsonl"),
        help="reviewed F0 JSONL data file",
    )
    args = parser.parse_args()
    examples = load_policy_training_examples(args.input)
    summary = {
        "schema_version": "cityagent.f0-data-validation.v1",
        "mode": "zero_model_validation",
        "input": str(args.input),
        "example_count": len(examples),
        "split_counts": dict(sorted(Counter(example.split for example in examples).items())),
        "action_counts": dict(
            sorted(Counter(str(example.expected["action"]) for example in examples).items())
        ),
    }
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
