# 0016 Agent RAG HTTP Adapter（A2）

**状态：已确认（2026-09-09）**

## 目标

让 A1 的受限 `policy_query` 工具通过 HTTP 调用既有 RAG 的 `GET /answer`，并将
真实 RAG 响应保守地映射为 Agent 的统一工具结果。Agent 不访问 RAG 的 Python
内部对象、MySQL、Milvus 或模型密钥。

## 用户场景

1. 用户查询已有资料支持的政策问题；Agent 保存 RAG 已校验的回答和完整来源快照。
2. 用户仅提供“第十条”；Agent 保留 RAG 的澄清信息并进入 `waiting_user`。
3. RAG 未找到依据、模型不可用或引用校验失败时，Agent 不改写其安全边界。
4. RAG 服务连接失败、超时或返回非预期 JSON 时，Agent 明确标为工具故障，不能
   误称资料库没有依据。

## 范围

1. 新增 `HttpPolicyQueryAdapter`，只调用配置的 RAG 基地址的 `GET /answer`。
2. 请求只传递 `query`、`city`、`limit`；超时、非 2xx 与无效 JSON 统一映射为执行
   故障，不泄露连接配置或响应原文。
3. 映射公开的 `query`、`status`、`answer`、`message`、`retrieval_mode` 和
   `citations` 字段；每张依据卡原样保存为来源快照。
4. 在 Agent 应用工厂中以显式依赖注入选择 Fake 或 HTTP Adapter；默认仍使用 Fake，
   防止本地开发或单元测试意外访问真实服务。
5. 提供不含密钥的 `RAG_API_BASE_URL` 配置说明；A2 的真实联调必须由显式环境配置
   启用。
6. 增加 Adapter 单元测试和 Agent 服务集成测试，全部使用 HTTP fake 或 mock。

## 非目标

- 不改变 RAG 的 `/answer`、检索、嵌入、提示词、评测、MySQL 或 Milvus 代码。
- 不将 RAG 与 Agent 合并为同一 FastAPI 应用，也不在本阶段创建 Docker Compose。
- 不调用 `/search` 或 `/hybrid-search` 来重复生成结论。
- 不生成 PPT、调用模型、迁移数据库或扩大演示资料范围。
- 不把 RAG 的未公开内部 `claims`、提示词、模型原始输出或错误堆栈作为 Agent 契约。

## 输入与输出契约

### HTTP 请求

```text
GET {RAG_API_BASE_URL}/answer?query={query}&city={city}&limit={limit}
```

`RAG_API_BASE_URL` 只能来自服务端配置；调用方不能提供 URL。`limit` 必须为 1–5。
Adapter 的默认连接/读取总时限为 15 秒，作为 A1 任务 60 秒总预算的一部分。

### RAG 成功响应

RAG 的公开响应包含：

```json
{
  "query": "...",
  "status": "grounded",
  "answer": "...",
  "message": "...",
  "retrieval_mode": "hybrid",
  "citations": [{"chunk_id": "...", "title": "..."}]
}
```

来源快照必须保留每张公开依据卡已有字段，至少包括 `chunk_id`、`content`、
`heading`、`page_number`、`clause_label`、`title`、`document_number`、`city`、
`source_url`、`file_hash`、版本/生效日期和 `last_verified_at`。缺失公开字段保存为
`null`，不得猜测。

| RAG `status` | Agent 执行结果 | Agent 后续行为 |
| --- | --- | --- |
| `grounded` | `completed` + `grounded` | 保存原回答与来源，任务成功 |
| `clarification_needed` | `completed` + `clarification_needed` | 任务进入 `waiting_user` |
| `insufficient_evidence` | `completed` + `insufficient_evidence` | 成功结束并说明资料不足 |
| `model_unavailable` | `completed` + `model_unavailable` | 保存公开依据；不把它当政策结论 |
| `citation_validation_failed` | `completed` + 同状态 | 隐藏回答正文，记录安全失败 |
| 其他或缺失 `status` | `invalid_response` | 工具故障；不推断业务结论 |

任何连接失败、超时、非 2xx、响应体无效或顶层字段类型不匹配，均返回
`execution.status = tool_unavailable`，并仅记录分类、HTTP 状态（若有）和耗时摘要。

## 验收标准

1. HTTP Adapter 仅请求已配置基地址的 `/answer`，参数准确且 `limit` 保持 1–5。
2. 五种公开 RAG 状态都映射为上表结果；`citation_validation_failed` 的 `answer`
   不进入任务响应或持久化工具记录。
3. 超时、连接失败、500、非 JSON、缺字段和未知状态都归为工具故障，绝不变成
   `insufficient_evidence`。
4. Adapter 和服务的单元测试不连接真实 RAG；A1 全部任务/API 测试保持通过。
5. 显式配置、经用户允许的真实联调中，记录一次 `grounded` 或安全失败的完整任务
   结果；若服务不可用，只记录故障而不重试模型调用。
6. 更新 A1/A2 验证记录、模块 README 和项目计划，不覆盖既有 RAG 文档。

## 测试样例

| 场景 | Fake HTTP 响应 | 预期 |
| --- | --- | --- |
| 已覆盖问题 | `grounded` + 两张依据卡 | 任务成功，原回答和完整快照可查 |
| 条款歧义 | `clarification_needed` | `waiting_user`，不生成结论 |
| 无资料 | `insufficient_evidence` | 成功结束，资料不足说明 |
| 模型不可用 | `model_unavailable` + 依据卡 | 不生成结论，保存可核对依据 |
| 引用校验失败 | `citation_validation_failed` | 无正文泄露，失败可解释 |
| HTTP 503 / 超时 | 无有效业务 JSON | `tool_unavailable`，不称无资料 |
| 非法 JSON / 未知状态 | 不符合契约 | `invalid_response`，不继续调度 |

## 待确认事项

1. 是否确认 A2 使用标准库 HTTP 客户端，还是允许新增一个明确版本范围的 HTTP 依赖？
   建议使用标准库，保持当前依赖最小。
2. 是否确认默认 RAG Adapter 总时限为 15 秒，并且 A2 对连接/5xx 不自动重试，避免
   触发 RAG 内部额外模型调用？
3. 是否授权在单元测试完成后对本机已配置 RAG 做一次只读真实联调？该操作可能触发
   `/answer` 内部模型调用；若不授权，A2 只交付模拟 HTTP 验证。
