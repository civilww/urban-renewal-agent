# 本地开发与资源准备

## 已验证环境

- Python 3.10.9
- 本项目隔离环境：`.venv/`
- 测试：`77 passed`
- 静态检查：`ruff check src tests evals` 通过

## 依赖安装

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e ".[dev,ingestion]"
```

如需真实 Milvus 语义检索，再额外安装嵌入依赖：

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[embeddings]"
```

## 运行检查

```powershell
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider
.\.venv\Scripts\ruff.exe check src tests evals
```

## 配置本地资源

1. 复制 `.env.example` 为 `.env`，只在本机填写账户密码；`.env` 不进入 Git。
2. 使用隔离资源：MySQL 数据库 `urban_renewal_agent` 与 Milvus 数据库 `urban_renewal_agent`。当前 Demo 不使用 Redis。
3. 先运行预检：

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe scripts\init_resources.py --check
```

4. 保持 `MILVUS_VECTOR_DIM=512` 与 `MILVUS_COLLECTION=document_chunks_bge_small_zh_v1` 成对配置；集合名、模型和维度必须一起变更。

真实数据库创建、迁移执行和文档入库必须在 `.env` 配置完成后单独执行。运行 migration 004 后，现有资料默认不会进入向量索引；必须通过已批准的审核清单受控重同步，才会恢复索引资格。