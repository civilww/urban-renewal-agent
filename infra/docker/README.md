# 应用镜像

本目录只定义 A3 的 `agent-api` 与 `rag-api` 镜像；两个镜像都从仓库根目录构建。

- `agent.Dockerfile` 启动独立的任务 API，且仅通过 HTTP 访问 RAG。
- `rag.Dockerfile` 启动既有 RAG API，读取由运行环境提供的 MySQL、Milvus 和模型配置。

使用方式、持久化与外部依赖配置见 `../compose.yaml` 和
`../compose.env.example`。在 Docker Desktop 可用后，执行：

```powershell
Copy-Item infra/compose.env.example infra/compose.env
docker compose --env-file infra/compose.env -f infra/compose.yaml config
```

不要把密钥写入镜像、Compose 文件或 `compose.env`。A3 不创建、迁移或清理 MySQL
和 Milvus；这些既有服务由用户明确盘点后连接。
