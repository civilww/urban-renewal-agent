# A3 基础多容器联调：部分验证记录（2026-09-19）

**结论：** A3 配置边界、Compose 插值和本地回归已通过；真实双容器启动尚未完成，原因是
Docker Hub 下载 `python:3.10-slim` 基础层异常缓慢。不得将本记录称为 Agent→RAG 成功联调。

## 已验证

- Docker Desktop 服务端为 29.5.3。
- 在不输出密钥、且将容器内数据库/向量库宿主机地址覆写为
  `host.docker.internal` 的条件下，`docker compose -f infra/compose.yaml config -q` 通过。
- A3 静态配置测试：`3 passed in 0.03s`。
- 项目隔离环境中，完整测试：`95 passed in 4.12s`；`ruff check src tests` 通过。
- Agent 与 RAG 是两个独立 Compose 服务；数据库和向量库未被定义为本应用服务，未创建、
  迁移或重建已有 MySQL/Milvus/MinIO 容器或数据卷。

## 未完成的运行时验证

- 两次构建均在拉取 `python:3.10-slim` 约 30MB 的系统层时长期停滞，未产出本项目镜像，
  因此也未创建 `agent-api` 或 `rag-api` 容器。
- 尚未验证容器健康检查、Agent 通过 `rag-api` 服务名的实际请求、失败路径持久化或
  Agent 容器重启后的任务恢复。
- 未调用外部模型；现有 MySQL 的可用性也未在本轮写入或变更。

## 续跑条件与步骤

Docker 镜像仓库下载恢复后，先重新执行 Compose build/up；再依次检查两个 `/health`、提交
一次受控 Agent 政策任务、核对 RAG 请求日志，并重启 `agent-api` 后读取同一任务。只有这些
步骤全部有结果，才能把 A3 标为运行时完成。

## 验证环境说明

全局 Python 的 anyio pytest 插件会在启动时挂起。验证使用项目内 `.venv` 并临时设置
`PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`；这不改变全局 Python 或项目运行时依赖。
