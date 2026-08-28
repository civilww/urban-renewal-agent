# Milvus

Milvus 是本项目的**语义召回层**，不是政策原文或版本的事实源。原始条文、文件版本、来源链接、审核状态和最后核验日期始终以 MySQL 为准。

## 首版配置

- 数据库：`urban_renewal_agent`
- 集合：`document_chunks_bge_small_zh_v1`
- 嵌入模型：`BAAI/bge-small-zh-v1.5`
- 向量维度：512
- 距离度量：COSINE
- 索引类型：FLAT

Demo 只有数百条文本块。FLAT 的特点是结果精确、规则容易解释；当企业资料规模增长后，再依据压测结果迁移 HNSW。

## collection 字段

| 字段 | 用途 |
| --- | --- |
| `chunk_id` | 主键；与 MySQL 的 `document_chunks.id` 一一对应 |
| `document_id` / `document_version_id` | 文件和版本定位 |
| `city` / `document_type` / `document_status` | 过滤条件 |
| `embedding` | 不保存文本的 512 维语义向量 |

不写入 `content`。检索命中后必须使用 `chunk_id` 回查 MySQL，才能生成带条文原文、版本、来源和核验日期的依据卡片。

## 初始化前检查

1. 在本机启动 Milvus，并确认 `http://127.0.0.1:19530` 可连接。
2. 将 `.env.example` 复制为本地 `.env`，保留 `MILVUS_VECTOR_DIM=512`。
3. 安装可选的嵌入依赖并下载模型后，才允许为已审核的现行政策文本块生成向量。
4. 首次真实写入前，先运行单元测试；真实写入后用返回的 `chunk_id` 回查 MySQL。

Milvus 不可用时，系统应继续提供 MySQL 精确关键词检索，且不伪造任何语义结果。
## 自动初始化

`MilvusVectorRepository.ensure_database()` 会先连接 Milvus 的 `default` 数据库，按需创建项目数据库；`ensure_collection()` 再创建 collection。真实 `upsert` 结束后会执行 `flush`，确保命令返回时记录已经可查询。

安装本地嵌入依赖：`python -m pip install -e ".[embeddings]"`。