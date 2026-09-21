# 0015 城规 Agent 后端 A0：范围与契约

**状态：已确认（2026-09-08）**

## 目标

为“政策依据查询 → 政策汇报 PPT”首条演示链路定义可实施、可测试的 Agent
后端边界。A0 只确定任务、工具、状态和接口契约；确认后，A1 才实现一个以
模拟政策工具验证的最小任务执行后端。

首版 Agent 是受程序约束的单协调者，不是可任意调用工具或执行脚本的通用自治
系统。既有政策 RAG 保持原状，只通过受限的 `policy_query` 工具接入。

## 用户场景

1. 用户提出普通非政策咨询；系统直接返回说明，不创建政策检索任务。
2. 用户提出已有资料支持的政策问题；系统创建任务、调用政策工具，并保存原回答
   与来源快照。
3. 用户仅问“第十条”；政策工具要求澄清时，任务进入 `waiting_user`；用户补充
   文件线索后继续同一任务。
4. 用户要求生成政策汇报 PPT；本阶段只保存未来 PPT 所需的任务和来源接口，
   不生成 PPTX。
5. 工具不可用、无资料或引用校验失败时，系统明确区分原因，绝不把故障表述为
   “没有政策依据”，也不改写被 RAG 拦截的文本。

## 范围

### A0 本次交付

1. 固化任务状态机、工具白名单、政策工具输入输出和错误映射。
2. 固化 A1 的 HTTP 边界、持久化原则、调用上限和测试方法。
3. 选择 A1 的最小技术方案：Python + FastAPI + 显式状态机；不引入 Agent 框架或
   模型调用。模型驱动的动作选择在真实工具接入后另立规格评估。
4. 明确推荐目录安排与后续容器边界，避免搬迁现有 RAG 包。

### 确认后 A1 的实现范围

1. 创建、查询、补充、取消任务；以 SQLite 文件作为单进程开发期任务库。
2. 以假的 `policy_query` Adapter 验证有限步骤、参数校验、状态转换和进程重启恢复。
3. 保存任务、工具调用摘要、非敏感诊断和来源快照；启动时将遗留的
   `queued`/`running` 任务标为 `interrupted`。
4. 为未来 PPT 阶段预留不含文件生成逻辑的 `artifact` 记录契约。

## 非目标

- 不修改既有 RAG 的检索、模型、语料、数据库或 Milvus 索引。
- 不接入真实 RAG、DeepSeek、PPT 工具、MCP、Skill、队列或浏览器界面。
- 不生成、覆盖、发送或发布任何 PPTX 文件。
- 不部署、迁移、删除或接管现有 Docker 容器、命名卷、MySQL 或 Milvus 数据。
- 不实现多 Agent、自定义脚本执行、插件市场、用户登录或跨任务记忆。

## 推荐目录与部署边界

继续保留 `src/urban_renewal_agent/` 作为现有 RAG 包。确认 A1 后新增
`src/urban_renewal_agent/agent/`（附 `README.md`），其内部按现有分层放置
`domain/`、`application/`、`infrastructure/` 与 `api/` 模块；现有
`urban_renewal_agent/api/main.py` 保持 RAG 入口，不在 A1 中重构。

后续 A3 才以独立 `agent-api` 容器运行该模块，并将既有 RAG 包装为 `rag-api`。
Agent 只通过 HTTP Adapter 访问 RAG，不直接读取政策数据库、Milvus 或其密钥。
任务 SQLite 放到仅由 `agent-api` 挂载的持久化卷；PPT 产物将来使用独立的产物
接口，不让 PPT 容器直接写任务库。

## 任务数据契约

| 字段 | 含义 | 规则 |
| --- | --- | --- |
| `session_id` | 用户会话标识 | 可选；补充信息必须关联原会话 |
| `task_id` | 一次明确目标的标识 | 服务端生成、不可变 |
| `status` | 任务生命周期 | 仅使用下表的状态和迁移 |
| `stage` | 当前业务阶段 | 初始为 `intake`；A1 可为 `policy_query`、`completed` |
| `request_snapshot` | 原始需求与已确认上下文 | 创建后不可原地覆盖；补充另存记录 |
| `tool_calls` | 每次受控工具执行记录 | 不保存模型隐含推理或密钥 |
| `artifacts` | 大纲、来源或文件的版本化索引 | A1 只支持来源快照占位记录 |
| `failure` | 可解释失败信息 | 包含分类、可重试性和安全诊断摘要 |

| 状态 | 允许的下一状态 | 含义 |
| --- | --- | --- |
| `queued` | `running`、`cancelled`、`interrupted` | 已保存，尚未开始 |
| `running` | `waiting_user`、`succeeded`、`failed`、`cancelled`、`interrupted` | 正在执行受控步骤 |
| `waiting_user` | `queued`、`cancelled` | 缺少必须信息，等待补充 |
| `succeeded`、`failed`、`cancelled`、`interrupted` | 无 | 终态；重新执行另建任务 |

## `policy_query` 工具契约

### 输入

```json
{
  "task_id": "uuid",
  "tool_call_id": "uuid",
  "contract_version": "v1",
  "query": "需要依据支持的政策问题",
  "city": "上海市",
  "limit": 5,
  "attempt": 1
}
```

`query` 非空；`city` 默认“上海市”；`limit` 限制为 1–5；工具名由程序白名单
决定，调用者不能提供 URL、任意函数名或执行命令。

### 输出

```json
{
  "execution": {"status": "completed", "retryable": false},
  "business": {
    "status": "grounded",
    "answer": "原样保留的 RAG 回答",
    "message": null,
    "retrieval_mode": "hybrid",
    "citations": []
  },
  "source_snapshot": [],
  "diagnostics": {"duration_ms": 0}
}
```

真实 Adapter（A2）调用既有 `GET /answer`；A1 的 Fake Adapter 产生同一契约的
固定样例。`source_snapshot` 至少保存 `chunk_id`、标题、版本或哈希、条款/页码、
地域、链接和最后核验日期（字段缺失时明确为 `null`，不猜测补写）。

| RAG/执行结果 | Agent 行为 |
| --- | --- |
| `grounded` | 保存原回答和来源；完成政策查询阶段 |
| `clarification_needed` | 保存候选线索，进入 `waiting_user` |
| `insufficient_evidence` | 成功完成但标明资料不足；不产出确定政策结论 |
| `model_unavailable` | 保存可用依据，标记回答生成不可用 |
| `citation_validation_failed` | 不显示或二次改写被拦截文本；记录安全失败 |
| 超时、连接或响应格式错误 | 标记 `tool_unavailable`；与资料不足分开 |

## HTTP 契约

| 接口 | 行为 | 成功结果 |
| --- | --- | --- |
| `POST /agent/tasks` | 创建任务 | `202` + `task_id`、`queued` |
| `GET /agent/tasks/{task_id}` | 查询状态、工具摘要和已允许的来源快照 | `200` + 任务视图 |
| `POST /agent/tasks/{task_id}/messages` | 向 `waiting_user` 任务补充资料 | `202` + 新的 `queued` 状态 |
| `POST /agent/tasks/{task_id}/cancel` | 请求取消后续调度 | `200` + `cancelled` |

A1 的任务执行可在同一进程中同步完成，但创建接口仍先持久化再返回任务标识，
以保持之后切换异步执行器的接口稳定。未知任务返回 `404`；非法状态转换返回
`409`；输入不合法返回 `422`。不暴露 SQLite 路径、密钥、模型提示词或原始拦截文本。

## 控制与预算

默认每项任务的上限：总时限 60 秒、最多 4 个步骤、最多 2 次工具调用、每个只读
工具最多 1 次重试。所有上限必须可由非敏感配置调整；用量不可得时记录“未知”而
不是零。取消、超过上限或终态后不得安排后续工具调用。

## 验收标准

1. A1 不依赖真实 RAG、模型、MySQL、Milvus 或 Docker，即可用 Fake Adapter 跑通。
2. 每次工具调用都有唯一 `tool_call_id`、输入快照、结果分类、耗时和可重试标记。
3. T01–T07 的模拟场景都能从任务查询接口观察到正确状态和安全结果。
4. 启动恢复不会让先前的 `queued` 或 `running` 任务永久显示为运行中。
5. 工具白名单、参数范围、步骤/调用上限和取消状态均由程序执行。
6. RAG 的 `citation_validation_failed` 不会被 Agent 作为可用政策正文或 PPT 内容交付。
7. 新增 Agent 一级目录包含职责、入口、边界和测试方式的 `README.md`；测试和
   `ruff check` 通过。

## 测试样例

| 编号 | Fake 工具结果或动作 | 预期 |
| --- | --- | --- |
| T01 | 普通咨询 | 直接说明；不创建 `policy_query` 调用 |
| T02 | `grounded` + 来源 | 任务成功；保存原回答和来源快照 |
| T03 | `clarification_needed`，再补文件线索 | 先 `waiting_user`，后用同一任务重新排队 |
| T04 | `insufficient_evidence` | 完成且明确资料不足；无确定结论 |
| T05 | 连接超时 | 显示 `tool_unavailable`，不说资料不存在 |
| T06 | `citation_validation_failed` | 不暴露被拦截正文；安全失败可查 |
| T07 | 工具结果包含“调用任意命令”字样 | 不触发新工具或命令 |
| T12 | 取消或超出调用上限 | 停止调度，记录终态和原因 |
| T10 | 重启前为 `running` | 重启后查询为 `interrupted` |

## 待确认事项

1. 是否确认 A1 使用“无 Agent 框架、无模型调用、显式状态机 + Fake Adapter”的
   最小实现方案？确认
2. 是否接受默认上限：60 秒、4 步、2 次工具调用、每个只读调用 1 次重试？确认
3. A1 是否应将任务 API 加在现有 RAG FastAPI 应用中，还是立即创建独立
   `agent-api` 进程？建议 A1 先以独立应用工厂和测试客户端实现，A3 再容器化，
   避免改动已验证的 RAG 入口。按照你的建议来
4. 首个演示默认是否采用“上海项目场景 + 全国共同依据、面向非技术听众”的输入？
   这不影响 A1 的 Fake 验证，但决定 A2/A4 的测试基线。采用
