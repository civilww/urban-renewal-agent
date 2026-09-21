"""Report non-secret readiness for A5/F1/F2; this never contacts a service or prints secrets."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from urban_renewal_agent.application.real_chain_preflight import inspect_real_chain_readiness


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dataset", type=Path, default=Path("data/training/policy_training_examples.jsonl")
    )
    args = parser.parse_args()
    result = inspect_real_chain_readiness(os.environ, args.dataset)
    print(json.dumps(result.to_dict(), ensure_ascii=False, sort_keys=True))
    return 0 if result.a2a_token_configured else 2


if __name__ == "__main__":
    raise SystemExit(main())
