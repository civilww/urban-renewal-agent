"""Static checks for A3's portable, least-privilege container boundary."""

from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_compose_keeps_agent_rag_boundary_and_task_volume_explicit() -> None:
    compose = (PROJECT_ROOT / "infra" / "compose.yaml").read_text(encoding="utf-8")

    assert "agent-api:" in compose
    assert "rag-api:" in compose
    assert "RAG_API_BASE_URL: http://rag-api:8000" in compose
    assert "agent_tasks:/var/lib/urban-renewal-agent" in compose
    assert "mysql:" not in compose
    assert "milvus:" not in compose


def test_images_use_distinct_public_fastapi_entrypoints() -> None:
    agent_image = (PROJECT_ROOT / "infra" / "docker" / "agent.Dockerfile").read_text(
        encoding="utf-8"
    )
    rag_image = (PROJECT_ROOT / "infra" / "docker" / "rag.Dockerfile").read_text(encoding="utf-8")

    assert "urban_renewal_agent.agent.api.main:create_agent_app" in agent_image
    assert "--factory" in agent_image
    assert "urban_renewal_agent.api.main:app" in rag_image
    assert "--retries 5 --timeout 180" in agent_image
    assert "--retries 5 --timeout 180" in rag_image
    assert "--upgrade pip" in rag_image
    assert (
        "--index-url https://download.pytorch.org/whl/cpu --extra-index-url https://pypi.org/simple torch==2.6.0"
        in rag_image
    )


def test_compose_example_keeps_secret_values_empty() -> None:
    example = (PROJECT_ROOT / "infra" / "compose.env.example").read_text(encoding="utf-8")

    assert "MYSQL_PASSWORD=" in example
    assert "LLM_API_KEY=" in example
