"""Promote explicitly reviewed F1 candidates into a new F0-compatible JSONL file."""

from __future__ import annotations

import argparse
from pathlib import Path

from urban_renewal_agent.application.policy_training_review import promote_reviewed_candidates


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source", required=True, type=Path, help="candidate JSONL with explicit review"
    )
    parser.add_argument(
        "--destination", required=True, type=Path, help="new output JSONL; must not exist"
    )
    parser.add_argument(
        "--audit-destination", type=Path, help="optional new promotion audit JSON; must not exist"
    )
    args = parser.parse_args()
    ids = promote_reviewed_candidates(
        args.source, args.destination, audit_destination=args.audit_destination
    )
    print(f"promoted {len(ids)} reviewed candidates to {args.destination}")
    if args.audit_destination is not None:
        print(f"wrote promotion audit manifest to {args.audit_destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
