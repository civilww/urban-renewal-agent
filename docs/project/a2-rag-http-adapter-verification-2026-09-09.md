# A2 RAG HTTP Adapter 验证记录（2026-09-09）

## 范围

完成 Agent `policy_query` 到现有 RAG `GET /answer` 的 HTTP Adapter。Adapter 只
使用 RAG 公开响应，并通过 `RAG_API_BASE_URL` 显式启用；未配置该变量时 Agent
仍使用 A1 的 Fake Adapter。

## 已实现与安全边界

- HTTP 请求仅包含 `query`、`city`、`limit`，并有 15 秒 Adapter 时限。
- 已映射 RAG 五种公开业务状态，并原样保存公开依据卡为来源快照。
- HTTP 非 2xx、连接故障、无效 JSON、字段类型错误和未知状态分别成为
  `tool_unavailable` 或 `invalid_response`，不被误称为资料不足。
- `citation_validation_failed` 的正文在 Adapter → Agent 任务边界再次清除，不能
  出现在任务响应或可查询的工具记录中。
- 既有 RAG 检索、模型、数据、索引和 API 路由均未修改。

## 验证

| 检查 | 结果 |
| --- | --- |
| A2 模拟 HTTP / Agent 契约测试 | 4 passed |
| A1 + A2 定向回归 | 15 passed |
| 全项目测试 | 92 passed |
| `ruff check src tests evals scripts` | 通过 |

## 真实联调

已启动临时本地 RAG 进程并验证 `GET /health` 返回 `200`。随后以新 HTTP Adapter
执行一次真实 `/answer` 任务；RAG 返回 HTTP 500，Agent 正确保存为
`tool_unavailable`，未重试、未宣称资料不足、未生成政策结论。

根因由本地 RAG 日志确认：MySQL `127.0.0.1:3306` 连接被拒绝。请求在检索阶段
失败，未进入模型生成；本轮没有产生模型调用。临时 RAG 进程已停止。

## 后续

待本机 MySQL 恢复后，可在 `RAG_API_BASE_URL=http://127.0.0.1:8000` 下再次执行
一次真实只读任务，验证 `grounded` 或其他公开安全状态。下一产品阶段为 A3
多容器联调；其规格需单独确认。
