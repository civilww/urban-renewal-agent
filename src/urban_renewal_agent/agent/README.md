# Agent 后端模块

本目录承载独立于既有 RAG API 的城规 Agent 最小后端。入口为
`urban_renewal_agent.agent.api.main.create_agent_app`；它只依赖公开的政策工具
契约，不读取 MySQL、Milvus 或 RAG 内部实现。

`domain/` 定义任务与工具契约，`application/` 编排有限状态机，
`infrastructure/` 提供 SQLite 任务库和 A1 的 Fake 政策工具，`api/` 提供 HTTP
入口。运行 A1 验证：`pytest tests/unit/test_agent_task_service.py tests/unit/test_agent_api.py`。

通过设置 `RAG_API_BASE_URL`，`HttpPolicyQueryAdapter` 会调用既有 RAG 的公开
`GET /answer` 接口；未设置时保持 Fake Adapter，避免测试或本地开发意外调用真实
服务。Adapter 的模拟验证见 `tests/unit/test_http_policy_query_*.py`；部署容器和
PPT 生成仍不属于当前实现范围。
