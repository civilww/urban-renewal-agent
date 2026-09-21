from __future__ import annotations

from pathlib import Path

import pytest

from urban_renewal_agent.multi_agent.api import _build_default_policy_service


def test_local_peft_policy_service_construction_does_not_load_missing_adapter(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("M1_POLICY_GENERATION_PATH", "policy_decision_model")
    monkeypatch.setenv("M1_POLICY_MODEL_PROVIDER", "local_peft")
    monkeypatch.setenv("M1_POLICY_LOCAL_ADAPTER_DIR", str(tmp_path / "not-created"))
    monkeypatch.setenv("M1_POLICY_TASK_DB", str(tmp_path / "policy.sqlite3"))

    service = _build_default_policy_service()

    assert service is not None
