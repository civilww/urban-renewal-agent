"""Deterministic policy-tool substitute used to verify A1 without external services."""

from __future__ import annotations

from urban_renewal_agent.agent.domain.models import PolicyQueryInput, PolicyQueryResult


class FakePolicyQueryAdapter:
    """Return fixed safe outcomes; all input remains data and never triggers commands."""

    def query(self, request: PolicyQueryInput) -> PolicyQueryResult:
        text = "\n".join((request.query, *request.context))
        if "服务不可用" in text:
            return PolicyQueryResult(
                execution_status="unavailable",
                retryable=True,
                message="政策工具连接失败。",
                diagnostics={"duration_ms": 1},
            )
        if "引用校验失败" in text:
            return PolicyQueryResult(
                execution_status="completed",
                retryable=False,
                business_status="citation_validation_failed",
                answer="不得暴露的拦截文本",
                diagnostics={"duration_ms": 1},
            )
        if "第十条" in request.query and not request.context:
            return PolicyQueryResult(
                execution_status="completed",
                retryable=False,
                business_status="clarification_needed",
                message="请补充第十条所属的文件线索。",
                diagnostics={"duration_ms": 1},
            )
        if "不存在" in text or "无资料" in text:
            return PolicyQueryResult(
                execution_status="completed",
                retryable=False,
                business_status="insufficient_evidence",
                message="资料不足，无法确认。",
                diagnostics={"duration_ms": 1},
            )
        source = {
            "chunk_id": "fake-policy-chunk-001",
            "title": "A1 模拟政策依据",
            "version": "v1",
            "location": "第十条",
            "city": request.city,
            "url": None,
            "last_verified_at": None,
        }
        return PolicyQueryResult(
            execution_status="completed",
            retryable=False,
            business_status="grounded",
            answer="模拟依据：居住区公共服务设施应结合政策要求配置。",
            retrieval_mode="fake",
            citations=(source,),
            source_snapshot=(source,),
            diagnostics={"duration_ms": 1},
        )
