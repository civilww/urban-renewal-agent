# 0019 M1 协调 Agent 与政策 Agent 的最小 A2A 协作

**状态：已确认；实施与本机验收完成（2026-09-19）。生命周期、SDK 路由及独立 Compose 服务的验证见 `docs/project/m1-a2a-initial-verification-2026-09-19.md`；模型调用仍未启用。**

## 目标

实现两个独立、仅本机可访问的 A2A 1.0 服务：协调 Agent 受理父任务并持久化远端
映射，政策 Agent 调用受控的既有 RAG 能力形成 `cityagent.policy-task.v1` 产物。
两服务均经共享令牌鉴权；协调 Agent 不读取政策库，政策 Agent 不生成 PPT。

## 用户场景

1. 用户提交“查询上海市居住区公共服务设施依据”的协调任务；协调 Agent 创建政策
   子任务，并返回父/远端任务标识和可查询状态。
2. 政策 Agent 取得可核验的 RAG 回答时，协调 Agent 只保存并转发来源快照、状态和
   明确的 `rag_answer` 路径；它不重新生成政策结论。
3. RAG 请求澄清、资料不足、引用校验失败或工具不可用时，协调 Agent 保留相应
   业务状态，不静默改走模型或将其写成“没有政策”。
4. 用户补充文件线索时，只续接同一个未终结的政策远端任务；对终结任务的修订创建
   关联的新任务。

## 范围

1. 使用 `a2a-sdk[fastapi]>=1.1.4,<1.2` 与 A2A 1.0 HTTP+JSON/REST 绑定实现
   `coordinator`、`policy` 两个独立 FastAPI 进程及内部 Agent Card。
2. 实现 SQLite 持久化的父/子任务映射、幂等键、远端 task/context ID、最后对账时间、
   预算计数和不可变产物版本。
3. 实现受限 `rag_answer` 路径；仅将 RAG 的公开状态、文本和来源快照转换为
   `cityagent.policy-task.v1`，不得调用模型补写或伪造 claims。
4. 提供独立配置项 `M1_POLICY_MODEL_BASE_URL`、`M1_POLICY_MODEL_API_KEY` 与
   `M1_POLICY_MODEL_ID=deepseek-flash`，但首个提交/澄清/故障验收不花费模型调用。
   真实 `evidence_model` 调用作为单独、明确记录的一次受控验收。
5. 对每个跨服务请求校验 Bearer 共享令牌、A2A 版本、载荷版本、允许角色、预算和
   请求幂等键；服务只绑定回环地址或 Compose 内部网络。

## 非目标

- 不实现汇报 Agent、PPTX、文件下载、注册中心、远端回调、队列、Redis 或公网暴露。
- 不修改既有 RAG `/answer`、`/hybrid-search` 的领域逻辑，不替换 A1/A2 API。
- 不在 M1 微调、下载或宣称本地 Qwen 模型可运行；不把 Fake 输出称为真实模型结果。
- 不以任意 URL、Shell、数据库或工具定义作为模型输入。

## 输入与输出

协调输入使用 `cityagent.policy-task.v1` 请求字段：`query`、`city`、`session_id`、
`idempotency_key` 和可选文件线索。输出始终包含本地 `parent_task_id`、远端
`remote_task_id`、A2A 状态、业务状态、生成路径和产物 ID。

政策产物必须符合规格 0018：`schema_version` 固定、`generation_path=rag_answer`、
`claims=[]`，并只保留本次 RAG 返回的 `source_snapshot`。任何不可用或校验失败路径
不得输出被拦截的正文。

## 验收标准

1. 两个进程各自暴露可校验的内部 Agent Card、A2A 1.0 版本声明和受限能力；缺少或错误
   令牌、版本、角色或载荷时请求被拒绝。
2. 提交、查询、补充、取消、终态修订和断线后对账均有自动化测试，父/子任务标识不会
   混用，终态历史不可原地覆写。
3. 真实 RAG 工具失败被保存为可解释的 `tool_unavailable`，不会调用模型或宣称无依据。
4. `rag_answer` 与未来 `evidence_model` 路径在持久化记录与接口响应中明确区分；引用
   失败不会自动切换路径。
5. 所有本地测试、Ruff 检查通过；真实双进程验证记录清楚区分容器/模型/RAG 依赖是否
   实际可用。

## 测试矩阵

| 场景 | 事件 | 预期 |
| --- | --- | --- |
| 未授权 | 缺少或错误 Bearer 令牌 | 401，不创建任务 |
| 创建 | 合法政策请求 | 一个父任务、一个远端映射和受限 RAG 调用 |
| 幂等 | 重复同一幂等键 | 返回原映射，不重复创建远端任务 |
| 澄清 | RAG 返回 clarification_needed | 等待补充，只续接原远端任务 |
| 工具故障 | RAG 不可达 | failed/tool_unavailable，无模型调用 |
| 终态修订 | 修改已完成任务 | 创建关联新任务，历史保持不变 |
| 预算 | 超过工具/时间上限 | 停止调度并留存原因 |

## 实施前提

- 使用规格 0018 中锁定的 A2A 1.0 与 SDK 1.1.x；不使用兼容降级模式。
- `CITYAGENT_A2A_SHARED_TOKEN` 与模型密钥仅通过未跟踪本机配置注入；示例配置必须留空。
- A3 的 Compose 基础镜像构建恢复后，再把两个 A2A 服务追加到独立服务层；本规格不接管
  已有 MySQL/Milvus/MinIO。
