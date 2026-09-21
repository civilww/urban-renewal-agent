from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def test_zero_model_validation_command_reports_f0_data_shape() -> None:
    project_root = Path(__file__).resolve().parents[2]
    completed = subprocess.run(
        [sys.executable, "scripts/validate_policy_training_data.py"],
        cwd=project_root,
        check=True,
        capture_output=True,
        text=True,
    )

    payload = json.loads(completed.stdout)
    assert payload["mode"] == "zero_model_validation"
    assert payload["example_count"] == 4
    assert payload["split_counts"] == {"development": 1, "test": 1, "train": 2}
