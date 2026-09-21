"""Register one already-rendered A5 PPTX from the worker-owned artifact root."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from urban_renewal_agent.multi_agent.ppt_artifact_service import PptArtifactService
from urban_renewal_agent.multi_agent.ppt_artifact_store import PptArtifactStore


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--artifact-root", type=Path, required=True)
    parser.add_argument("--report-mapping-id", required=True)
    parser.add_argument("--draft-version", type=int, required=True)
    parser.add_argument("--page-count", type=int, required=True)
    parser.add_argument("--filename", required=True)
    parser.add_argument("--artifact-id")
    args = parser.parse_args()

    service = PptArtifactService(PptArtifactStore(args.database), args.artifact_root)
    manifest = service.prepare_manifest(
        report_mapping_id=args.report_mapping_id,
        draft_version=args.draft_version,
        page_count=args.page_count,
        filename=args.filename,
        artifact_id=args.artifact_id,
    )
    print(json.dumps(service.register(manifest), ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
