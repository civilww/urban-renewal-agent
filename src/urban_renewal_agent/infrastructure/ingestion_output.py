"""Filesystem writer for reviewable ingestion intermediate artifacts."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from urban_renewal_agent.domain.ingestion_models import IngestionResult


def write_ingestion_result(*, result: IngestionResult, output_root: Path, run_id: str | None = None) -> Path:
    """Write one non-overwriting JSONL snapshot and return its directory."""

    resolved_run_id = run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = output_root / resolved_run_id
    if run_dir.exists():
        raise FileExistsError(f"Refusing to overwrite existing ingestion output: {run_dir}")
    run_dir.mkdir(parents=True)

    _write_jsonl(run_dir / "documents.jsonl", (record.to_dict() for record in result.documents))
    _write_jsonl(run_dir / "chunks.jsonl", (record.to_dict() for record in result.chunks))
    report = {
        "run_id": resolved_run_id,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "summary": result.summary,
        "errors": [
            {
                "source_path": record.source_path,
                "status": record.status.value,
                "error_code": record.error_code,
                "error_message": record.error_message,
            }
            for record in result.documents
            if record.error_code is not None
        ],
    }
    (run_dir / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return run_dir


def _write_jsonl(path: Path, records: object) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        for record in records:
            stream.write(json.dumps(record, ensure_ascii=False, sort_keys=True))
            stream.write("\n")
