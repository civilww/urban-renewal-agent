from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def test_default_cli_writes_a_dry_run_manifest(tmp_path: Path) -> None:
    manifest_path = tmp_path / "manifest.json"

    completed = subprocess.run(
        [
            sys.executable,
            "scripts/prepare_lora_experiment.py",
            "--manifest",
            str(manifest_path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )

    result = json.loads(completed.stdout)
    assert result["mode"] == "dry_run"
    assert result["training_ready"] is False
    assert (
        json.loads(manifest_path.read_text(encoding="utf-8"))["record_sha256"]
        == result["record_sha256"]
    )


def test_training_switch_rejects_seed_data_before_loading_training_dependencies(
    tmp_path: Path,
) -> None:
    output_dir = tmp_path / "adapter"

    completed = subprocess.run(
        [
            sys.executable,
            "scripts/prepare_lora_experiment.py",
            "--run-training",
            "--output-dir",
            str(output_dir),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert completed.returncode != 0
    assert "below the F1 minimum" in completed.stderr
    assert not output_dir.exists()
