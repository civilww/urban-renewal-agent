"""Deterministic, evidence-preserving contracts for the A4 report draft stage."""

from __future__ import annotations

from dataclasses import dataclass

from urban_renewal_agent.multi_agent.contracts import POLICY_TASK_SCHEMA_VERSION

REPORT_TASK_SCHEMA_VERSION = "cityagent.report-task.v1"


@dataclass(frozen=True)
class ReportTaskRequest:
    """Validated input for a report draft; it never grants model or file access."""

    policy_artifact: dict[str, object]
    audience: str
    slide_count: int
    session_id: str
    idempotency_key: str
    template_preference: str | None = None

    @classmethod
    def from_dict(cls, payload: object) -> ReportTaskRequest:
        if not isinstance(payload, dict):
            raise TypeError("report payload must be an object")
        allowed = {
            "schema_version",
            "policy_artifact",
            "audience",
            "slide_count",
            "session_id",
            "idempotency_key",
            "template_preference",
        }
        if set(payload) - allowed or payload.get("schema_version") != REPORT_TASK_SCHEMA_VERSION:
            raise ValueError("unsupported report payload")
        required = ("audience", "session_id", "idempotency_key")
        if not all(
            isinstance(payload.get(name), str) and payload[name].strip() for name in required
        ):
            raise ValueError("audience, session_id and idempotency_key must be non-empty strings")
        if not isinstance(payload.get("policy_artifact"), dict):
            raise TypeError("policy_artifact must be an object")
        slide_count = payload.get("slide_count")
        if (
            not isinstance(slide_count, int)
            or isinstance(slide_count, bool)
            or not 6 <= slide_count <= 8
        ):
            raise ValueError("slide_count must be an integer from 6 to 8")
        preference = payload.get("template_preference")
        if preference is not None and not isinstance(preference, str):
            raise ValueError("template_preference must be a string when supplied")
        return cls(
            policy_artifact=dict(payload["policy_artifact"]),
            audience=str(payload["audience"]).strip(),
            slide_count=slide_count,
            session_id=str(payload["session_id"]).strip(),
            idempotency_key=str(payload["idempotency_key"]).strip(),
            template_preference=preference.strip()
            if isinstance(preference, str) and preference.strip()
            else None,
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "schema_version": REPORT_TASK_SCHEMA_VERSION,
            "policy_artifact": self.policy_artifact,
            "audience": self.audience,
            "slide_count": self.slide_count,
            "session_id": self.session_id,
            "idempotency_key": self.idempotency_key,
            "template_preference": self.template_preference,
        }


def render_report_draft(request: ReportTaskRequest) -> tuple[str, dict[str, object]]:
    """Create a fixed outline only when an input policy artifact is accepted."""

    artifact = request.policy_artifact
    if not _is_accepted_policy_artifact(artifact):
        return "policy_artifact_not_accepted", {
            "schema_version": REPORT_TASK_SCHEMA_VERSION,
            "business_status": "policy_artifact_not_accepted",
            "message": "汇报 Agent 只接受已验收的 grounded 政策产物。",
            "draft": None,
            "source_snapshot": [],
        }
    sources = [dict(item) for item in artifact["source_snapshot"] if isinstance(item, dict)]
    citation_ids = [
        str(item["chunk_id"]) for item in sources if isinstance(item.get("chunk_id"), str)
    ]
    pages: list[dict[str, object]] = [
        {
            "title": "城市更新政策汇报",
            "body": request.audience,
            "notes": "内容稿，非 PPTX 文件。",
            "citation_ids": [],
        },
        {
            "title": "问题与适用范围",
            "body": "仅使用输入的已验收政策依据；地方覆盖范围需人工核验。",
            "notes": "不新增事实。",
            "citation_ids": [],
        },
        {
            "title": "已验收政策结论",
            "body": str(artifact["answer"]),
            "notes": "保留输入正文。",
            "citation_ids": citation_ids,
        },
        {
            "title": "依据与来源",
            "body": "来源清单见本内容稿附带快照。",
            "notes": "不改写来源。",
            "citation_ids": citation_ids,
        },
        {
            "title": "资料缺口与下一步",
            "body": "请人工核验项目所在地的补充政策与适用条件。",
            "notes": "不将资料缺口表述为政策结论。",
            "citation_ids": [],
        },
        {
            "title": "交付前核验",
            "body": "核对逐页引用、听众与模板，再进入 A5 文件生成。",
            "notes": "本阶段不生成文件。",
            "citation_ids": [],
        },
    ]
    while len(pages) < request.slide_count:
        pages.append(
            {
                "title": "补充页",
                "body": "待人工补充经核验的材料。",
                "notes": "不生成新事实。",
                "citation_ids": [],
            }
        )
    return "draft_ready", {
        "schema_version": REPORT_TASK_SCHEMA_VERSION,
        "business_status": "draft_ready",
        "message": "已生成确定性内容稿，尚未生成 PPTX。",
        "draft": {
            "version": 1,
            "audience": request.audience,
            "template_preference": request.template_preference,
            "pages": pages,
        },
        "source_snapshot": sources,
    }


def _is_accepted_policy_artifact(artifact: dict[str, object]) -> bool:
    return (
        artifact.get("schema_version") == POLICY_TASK_SCHEMA_VERSION
        and artifact.get("generation_path") in {"rag_answer", "policy_decision_model"}
        and artifact.get("business_status") == "grounded"
        and isinstance(artifact.get("answer"), str)
        and bool(str(artifact["answer"]).strip())
        and isinstance(artifact.get("source_snapshot"), list)
    )
