# 源码结构

`src/urban_renewal_agent/` 是当前本地后端的唯一 Python 包。

| 目录 | 职责 |
|---|---|
| `api/` | FastAPI 路由与 HTTP 输入输出，不放检索逻辑 |
| `application/` | 用例编排，例如问题路由和检索降级策略 |
| `domain/` | 与框架无关的领域类型和业务规则 |
| `infrastructure/` | MySQL、Redis、Milvus 等外部依赖适配器 |

文档解析和实际 RAG 检索在对应 Spec 确认并有样例语料后再添加。
