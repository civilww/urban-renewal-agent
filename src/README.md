# 源码结构

`src/urban_renewal_agent/` 是当前本地后端的唯一 Python 包。

| 目录 | 职责 |
|---|---|
| `api/` | FastAPI 路由与 HTTP 输入输出，不放检索逻辑 |
| `application/` | 用例编排，例如问题路由和检索降级策略 |
| `domain/` | 与框架无关的领域类型和业务规则 |
| `infrastructure/` | MySQL、Milvus、嵌入模型和 OpenAI-compatible 模型等外部依赖适配器 |

当前已实现文档解析、MySQL 精确检索、Milvus 语义检索、RRF 混合检索与受约束回答。每项能力的行为边界和验收依据以 `docs/specs/` 为准。
