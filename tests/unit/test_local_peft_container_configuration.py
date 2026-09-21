from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_local_peft_mode_has_explicit_read_only_compose_configuration() -> None:
    compose = (PROJECT_ROOT / "infra" / "compose.yaml").read_text(encoding="utf-8")
    example = (PROJECT_ROOT / "infra" / "compose.env.example").read_text(encoding="utf-8")
    dockerfile = (PROJECT_ROOT / "infra" / "docker" / "policy.Dockerfile").read_text(
        encoding="utf-8"
    )

    assert "dockerfile: infra/docker/policy.Dockerfile" in compose
    assert "M1_POLICY_MODEL_PROVIDER: ${M1_POLICY_MODEL_PROVIDER:-openai_compatible}" in compose
    assert "M1_POLICY_LOCAL_ADAPTER_DIR: ${M1_POLICY_LOCAL_ADAPTER_DIR:-}" in compose
    assert "M1_POLICY_LOCAL_ADAPTER_HOST_DIR" in compose
    assert ":/opt/policy-adapters:ro" in compose
    assert '".[a2a,training]"' in dockerfile
    assert "M1_POLICY_MODEL_PROVIDER=openai_compatible" in example
    assert "M1_POLICY_LOCAL_ADAPTER_DIR=" in example
    assert "M1_POLICY_LOCAL_ADAPTER_HOST_DIR=" in example
