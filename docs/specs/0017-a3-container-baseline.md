# 0017 A3 基础多容器联调

**状态：已完成（2026-09-19）。详见 `docs/project/a3-container-baseline-verification-2026-09-19.md`；真实有依据回答仍受 MySQL 可达性限制。**

## 目标

将现有 RAG API 与已实现的 Agent 任务 API 放入同一个受控 Compose 应用，证明
Agent 能通过服务名调用 RAG，并在应用重建后保留自己的任务记录。A3 只容器化
既有 A1/A2 能力；不实现 A2A、多 Agent、PPT 或模型训练。

## 用户场景

1. 开发者用一条文档化命令启动 `agent-api` 与 `rag-api`，Agent 使用
   `http://rag-api:8000` 而非 `127.0.0.1` 访问 RAG。
2. 用户提交政策任务后，可通过 Agent API 查询任务和其 RAG 工具调用记录。
3. 重建 `agent-api` 容器后，已完成任务仍能查询；运行中任务按既有规则标为
   `interrupted`，不能永久显示运行中。
4. MySQL、Milvus 或 RAG 回答依赖不可用时，Agent 将其标为工具故障，不把它说成
   “资料不足”。

## 范围

1. 新增版本固定的 Compose 文件、两个应用 Dockerfile、非敏感环境变量样例和启动
   / 停止 / 日志 / 故障诊断说明。
2. `agent-api` 使用 `uvicorn urban_renewal_agent.agent.api.main:create_agent_app --factory`；
   `rag-api` 使用现有 `urban_renewal_agent.api.main:app`。不得将两个 FastAPI 应用
   合并或复制 RAG 源码。
3. Agent 容器使用持久化 `agent_tasks` 卷，并将 `AGENT_TASK_DB` 指向卷内 SQLite。
   仅当配置 `RAG_API_BASE_URL=http://rag-api:8000` 时启用既有 HTTP Adapter。
4. 为 RAG 模型缓存预留独立卷；MySQL、Milvus、etcd 和 Milvus-MinIO 使用现有
   经盘点的资源或在确认后的 Compose profile 中创建，不自动接管、重建或清空数据。
5. 定义进程存活、依赖可达和业务烟雾测试三层检查；`/health` 仅证明进程存活，
   不得写成数据库或模型已就绪。
6. 记录端口、网络、卷、环境变量和应用镜像版本；所有密钥留在 Git 忽略的本地
   配置或部署环境中。

## 非目标

- 不迁移、删除、重建或自动初始化现有 MySQL/Milvus 数据卷。
- 不改变 RAG 检索、语料、模型供应商、数据库 schema 或入库流程。
- 不实现 A2A、协调/政策/汇报三个服务、PPT、Redis、队列、远程访问或身份系统。
- 不将训练、模型服务、PPT worker、独立 MinIO 作为 A3 常驻服务。
- 不把容器启动或 `/health` 通过包装为真实政策回答成功。

## 服务与配置契约

| 服务 | 容器内入口 | 依赖与权限 | 持久化 |
| --- | --- | --- | --- |
| `agent-api` | `:8001`，任务 API | 仅 HTTP 调用 `rag-api`；不持有 MySQL/Milvus 凭据 | `agent_tasks` 卷 |
| `rag-api` | `:8000`，既有 RAG API | 读取 MySQL/Milvus；按当前配置调用回答模型 | 模型缓存卷；不写政策事实 |
| `mysql`（可选 profile/既有实例） | `:3306` | RAG 专用最小权限账号 | 既有或明确新建的命名卷 |
| `milvus` 及依赖（可选 profile/既有实例） | `:19530` | 仅 RAG 连接 | 各自独立卷 |

最低环境变量：

```text
# agent-api
AGENT_TASK_DB=/var/lib/urban-renewal-agent/tasks.sqlite3
RAG_API_BASE_URL=http://rag-api:8000

# rag-api（值由本机秘密配置提供）
MYSQL_HOST=mysql
MYSQL_PORT=3306
MILVUS_URI=http://milvus:19530
```

同一 Compose 网络内只使用服务名和容器端口；主机对外端口仅为本地调试映射。
Agent 不读取或传递 RAG 的数据库密码、模型密钥或模型缓存路径。

## 启动与恢复规则

1. 启动前先以只读方式盘点已有容器、网络、卷、绑定路径和数据归属，并明确使用
   “既有外部资源”还是“本次新建 profile”。
2. Compose 不在启动时执行迁移、入库、索引重建或模型下载以外的隐式数据动作。
3. `agent-api` 启动后恢复其 SQLite 中未完成任务为 `interrupted`；它不直接修改
   RAG、MySQL 或 Milvus 的任何状态。
4. 需要重新执行的终态任务创建关联新任务；不覆盖旧任务或其工具结果。
5. 停止或重建应用容器不删除命名卷；显式删除卷属于独立、需另行确认的操作。

## 验收标准

1. 在干净的项目网络中，Agent 通过 `rag-api:8000` 成功发起一次 A2 HTTP 请求；
   请求实际到达 RAG，结果如实映射为 `grounded`、澄清、资料不足、模型不可用或
   工具故障之一。
2. RAG 数据依赖不可用时，Agent 记录 `tool_unavailable` 或 `invalid_response`，
   不产生确定政策结论。
3. `agent-api` 重建后，已完成任务可查；模拟的运行中任务变为 `interrupted`。
4. Agent 镜像中不含 MySQL/Milvus/模型密钥，且 `agent-api` 不直接连这些端口。
5. 启动说明能区分进程健康、依赖诊断和真实业务烟雾测试，并记录实际结果。
6. Compose 配置可通过 `docker compose config`；单元测试和 Ruff 保持通过。

## 测试样例

| 场景 | 操作 | 预期 |
| --- | --- | --- |
| 网络调用 | Agent 容器提交政策任务 | RAG 日志显示来自 Agent 的请求；任务有工具记录 |
| RAG 500/断网 | 停止 RAG 或模拟非 2xx | Agent 安全失败，不称无依据 |
| MySQL 不可用 | RAG 返回依赖故障 | 不伪装为成功或 `insufficient_evidence` |
| Agent 重建 | 保存任务后重建 `agent-api` | 历史任务可查；未完成任务中断可见 |
| 卷保护 | 停止/启动应用 | `agent_tasks` 数据仍在；不改政策数据卷 |
| 配置检查 | `docker compose config` | 无明文密钥、服务名和卷引用一致 |

## 待确认事项

1. A3 是否先连接用户已有的 MySQL/Milvus 容器，还是在独立 Compose profile 中新建
   一套演示资源？建议先盘点后复用已有经验证数据，避免复制或误删资料。
2. 是否同意 A3 仅暴露本机回环端口 `8000/8001`，不开放局域网或公网访问？
3. RAG 的模型缓存是否允许在首个容器启动时下载；若不允许，应预构建或挂载本地
   已审核缓存，并记录版本。
4. MySQL 恢复后，是否授权一条真实只读 A2 请求作为 A3 业务烟雾测试？该调用可能
   触发既有回答模型；未授权时只验证故障和模拟路径。
