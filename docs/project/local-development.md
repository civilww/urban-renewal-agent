# 本地开发与资源准备

## 已验证环境

- Python 3.10.9
- 本项目隔离环境：`.venv/`
- 测试：`5 passed`
- 静态检查：`ruff check src scripts tests` 通过

## 依赖安装

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]" -r requirements-test.txt
```

## 运行检查

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check src scripts tests
```

## 配置本地资源

1. 复制 `.env.example` 为 `.env`，只在本机填写账户密码；`.env` 不进入 Git。
2. 使用隔离资源：MySQL 数据库 `urban_renewal_agent`、Milvus 数据库 `urban_renewal_agent`、Redis 专属空数据库编号。
3. 先运行预检：

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe scripts\init_resources.py --check
```

4. 等选定 Embedding 模型后，填写 `MILVUS_VECTOR_DIM`。向量维度是模型契约，不能随意指定；之后再创建 `document_chunks_v1` 空集合。

真实数据库创建、迁移执行和文档入库必须在 `.env` 配置完成后单独执行。
