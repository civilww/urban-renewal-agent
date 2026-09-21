# A1 Agent 最小后端验证记录（2026-09-08）

## 范围

本轮完成已确认的 A0 规格中 A1 最小实现：独立 Agent 应用工厂、SQLite 单进程
任务库、受限任务状态机，以及不依赖外部服务的 Fake `policy_query` Adapter。

未接入真实 RAG HTTP API、模型、MySQL、Milvus、Docker 或 PPT 生成工具；没有
读取或修改现有政策资料、索引、容器或数据卷。

## 已实现

- `POST /agent/tasks`、任务查询、澄清补充和取消接口。
- `queued`、`running`、`waiting_user`、`succeeded`、`failed`、`cancelled`、
  `interrupted` 状态及重启恢复。
- 固定工具白名单与 1–5 的政策结果数量限制；任务默认至多 4 步、2 次工具调用。
- 来源快照、工具调用输入/结果摘要和非敏感失败分类的本地持久化。
- `clarification_needed`、`insufficient_evidence`、工具不可用与
  `citation_validation_failed` 的不同处理。
- 引用校验失败时，原始被拦截正文不会写入任务响应或可查询的工具记录。

## 验证

| 检查 | 结果 |
| --- | --- |
| A1 单元/API 测试 | 10 passed |
| 全项目测试 | 87 passed |
| `ruff check src tests evals scripts` | 通过 |

测试全部使用 Fake Adapter 和临时 SQLite 文件；没有发生真实模型调用或外部服务
连接。

## 遗留与下一步

A2 才实现 `policy_query` 的 HTTP Adapter，调用既有 RAG `GET /answer` 并按
`0015` 规格保存其状态和来源。真实 RAG 联调前先检查服务可用性；不扩大 RAG
检索范围、不修改其算法或数据。
