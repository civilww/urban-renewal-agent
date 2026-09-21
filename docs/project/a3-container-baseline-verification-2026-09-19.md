# A3 基础多容器联调验证（2026-09-19）

**结论：** A3 已完成。Agent API 与 RAG API 已作为两个独立容器实际启动；Agent 通过
Compose 服务名调用 RAG，并在 RAG 的 MySQL 依赖不可达时安全持久化工具故障。Agent
容器重启后，同一任务仍可读取。此记录不把依赖故障写成成功的政策回答。

## 容器与配置

- Docker Desktop 服务端：29.5.3。
- `docker compose -f infra/compose.yaml config -q` 通过；配置以进程内环境读取本地密钥，
  不输出或修改 `.env`。
- 两个镜像均构建成功：`agent-api` 与 `rag-api`。RAG 显式使用 PyTorch 2.6 CPU wheel，
  避免未启用容器 GPU 时下载 CUDA 运行包；安装命令有 5 次重试、180 秒下载超时。
- Compose 仅创建本项目网络、`agent_tasks` 与 `rag_model_cache` 卷，以及两个应用容器；
  未创建、迁移、重建或接管既有 MySQL、Milvus、MinIO 容器和数据卷。

## 运行时结果

1. `GET http://127.0.0.1:8000/health` 与 `:8001/health` 均返回 `status=ok`、
   `version=0.1.0`。
2. 提交一次 Agent 政策任务后，任务记录了 1 次 `policy_query` 调用。RAG 日志显示其
   `/answer` 被 Agent 容器访问。
3. RAG 在连接 `host.docker.internal` 的 MySQL 时返回网络不可达；Agent 将该 HTTP
   故障持久化为 `failed` / `tool_unavailable`，不展示答案、不调用模型、也不说“没有政策”。
4. 重启 `agent-api` 后，原任务仍可查询，状态仍为 `failed`、故障类别仍为
   `tool_unavailable`，且保留 1 次工具调用记录。

## 代码验证

- A3 容器配置测试：`3 passed in 0.07s`。
- 完整测试：`95 passed in 2.55s`。
- `ruff check src tests`：通过。
- 本次新增 A3 测试文件的 Ruff 格式检查：通过。全库格式检查仍会要求重排 36 个既有
  文件，未将无关格式化混入本次变更。

## 已知限制与下一步

RAG 进程和容器网络已验证，但真实有依据的 RAG 成功回答仍依赖 MySQL 对
`host.docker.internal:3306` 可达。该依赖恢复后，应重新提交同类受控任务，验证
`grounded`、`clarification_needed` 或 `insufficient_evidence` 的成功业务状态；此步骤
不需要重建 A3 镜像或任务卷。

验证使用项目内 `.venv`；全局 Python 的 anyio pytest 插件会在启动期挂起，因此测试命令
临时设置 `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`，未修改全局 Python 安装。
