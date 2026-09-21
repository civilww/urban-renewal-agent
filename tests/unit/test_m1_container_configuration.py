"""Static checks for the isolated M1 A2A Compose service layer."""

from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_compose_uses_separate_m1_services_task_volumes_and_internal_rag_path() -> None:
    compose = (PROJECT_ROOT / "infra" / "compose.yaml").read_text(encoding="utf-8")

    assert "policy-a2a:" in compose
    assert "coordinator-a2a:" in compose
    assert "RAG_API_BASE_URL: http://rag-api:8000" in compose
    assert "M1_POLICY_A2A_URL: http://policy-a2a:8011" in compose
    assert "policy_a2a_tasks:/var/lib/urban-renewal-agent" in compose
    assert "coordinator_a2a_tasks:/var/lib/urban-renewal-agent" in compose
    assert "mysql:" not in compose
    assert "milvus:" not in compose


def test_agent_image_installs_the_pinned_a2a_extra_and_example_keeps_secrets_empty() -> None:
    dockerfile = (PROJECT_ROOT / "infra" / "docker" / "agent.Dockerfile").read_text(
        encoding="utf-8"
    )
    example = (PROJECT_ROOT / "infra" / "compose.env.example").read_text(encoding="utf-8")

    assert '".[a2a]"' in dockerfile
    assert "CITYAGENT_A2A_SHARED_TOKEN=" in example
    assert "M1_POLICY_MODEL_API_KEY=" in example
    assert "M1_POLICY_MODEL_ID=deepseek-flash" in example
