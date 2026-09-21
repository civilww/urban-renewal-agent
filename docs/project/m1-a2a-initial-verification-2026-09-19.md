# M1 A2A 最小协作初始验证（2026-09-19）

## 结论

M1 的第一段可执行安全链路已完成：协调 Agent 与政策 Agent 可作为两个独立的本机
FastAPI 进程运行，通过受共享 Bearer 令牌和 `A2A-Version: 1.0` 保护的
`/message:send` 与 `/tasks/{id}` 交换 `cityagent.policy-task.v1` 任务。

协调 Agent 在 SQLite 中保存父任务、远端任务和幂等键；政策 Agent 只调用既有 RAG
`/answer` 公共接口，输出固定 `generation_path=rag_answer` 与 `claims=[]`。这一阶段
没有配置或调用 `M1_POLICY_MODEL_*` 模型。

后续已完成 SDK 与容器服务层：Policy 和 Coordinator 均由 A2A SDK 1.1.4 的
JSON-RPC 路由承载，并作为独立 Compose 服务实际构建、启动和健康。Coordinator 的
REST 请求、读取对账及 SDK `GetTask` 均在运行容器中命中同一 SQLite 任务记录。


## 自动验证

- 生命周期、SDK 路由与容器配置定向测试均通过；SDK/M1/容器最近定向组合为 4 passed。
- 项目完整测试：106 passed。
- `ruff check src tests`：通过。

覆盖范围包括：Agent Card 与消息接口拒绝缺失令牌/版本、RAG 工具故障映射为
`TASK_STATE_FAILED/tool_unavailable` 且没有正文或 claims，以及重复幂等键不重复创建
父/远端映射。

## 本机双进程验证

使用临时共享令牌、临时 SQLite 文件和回环端口 8011/8012 启动两个进程；不修改
`.env`，不触碰已运行的 A3 容器或其数据卷。协调 Agent 向政策 Agent 发出真实的本机
A2A HTTP 请求，政策 Agent 再调用 A3 已运行的 RAG 服务。

结果：两个健康检查均为 `ok`；返回任务同时具有父任务和远端任务 ID，父任务随后可由
`/tasks/{id}` 读取。RAG 的 MySQL 依赖仍不可达，因此结果为
`TASK_STATE_FAILED`、`tool_unavailable` 和 `generation_path=rag_answer`。这正是预期
的安全传播；没有把它写成无依据，也没有调用模型。

## 生命周期补充验证

后续实现了澄清任务在相同远端 ID 上继续、终态任务的关联新任务、输入等待中的取消、
每个政策任务最多两次 RAG 调用，以及协调 Agent 读取任务时向政策 Agent 的实际对账。
四项生命周期测试与先前 3 项测试均通过；完整项目回归为 102 passed，Ruff 通过。

第二次临时双进程验证确认：Coordinator 的 `GET /tasks/{id}` 触发对 Policy 的受鉴权
读取，并在返回任务元数据中带有 `lastReconciledAt`。RAG 的 MySQL 依赖仍不可达，结果
继续是 `tool_unavailable`；这不是有依据回答成功。

## Compose 真实联调

`policy-a2a` 和 `coordinator-a2a` 均使用独立的任务 SQLite 卷、仅绑定本机回环端口，
并以服务名进行内部调用；既有 MySQL、Milvus 和 MinIO 不被纳入或挂载。两个服务已真实
健康。通过 Coordinator 提交任务后，父任务和远端任务 ID 均存在；随后 REST 读取触发远端
对账并返回对账时间，SDK JSON-RPC `GetTask` 同样返回该持久化任务。

RAG 到 MySQL 的既有连接仍不可用，真实结果因而为 `TASK_STATE_FAILED`、
`tool_unavailable` 和 `generation_path=rag_answer`。这是经验证的安全传播，不是有依据
政策回答成功，也没有模型调用。

## M1 范围结论

Spec 0019 的本地最小协作范围已完成：澄清续接、终态关联修订、取消、断线后对账、工具
