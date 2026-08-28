# 可信元数据与运行时硬化：真实验证记录

**日期：** 2026-08-27  
**状态：** 已完成真实迁移、重同步、索引、本地检索验证与负向过滤验证；`.env` 集合名已由用户手动同步，配置漂移待办已关闭。

## 范围

本记录验证 Spec 0014 的真实运行部分：审核元数据持久化、可信向量筛选、运行时复用后的本地检索，以及可复现的服务恢复过程。

本轮不执行外部回答模型调用，不删除浏览器临时目录，不删除既有 Docker 容器或数据卷，不自动合并远端分支。

## 服务恢复

- 恢复已有 `milvus-etcd`、`milvus-minio`、`milvus-redis` 与 `milvus-standalone` 容器。
- 确认 Milvus 在本机 `19530` 监听。
- 未找到原项目 MySQL 容器或可识别的项目数据卷，因此创建隔离的 `urban-renewal-mysql` 容器和 `urban-renewal-mysql-data` 数据卷，仅绑定 `127.0.0.1:3306`。
- 未触碰其他 Docker 项目的容器、镜像或数据卷。

## 数据库迁移与受控重同步

1. 确认资源配置完整，并创建/确认数据库 `urban_renewal_agent`。
2. 按顺序执行：
   - `001_initial_schema.sql`
   - `002_add_version_amendment_date.sql`
   - `003_add_document_last_verified_at.sql`
   - `004_persist_document_review_metadata.sql`
3. schema 核对通过：`documents.review_status`、`documents.evidence_layer` 和 `idx_documents_vector_eligibility` 均已存在。
4. MySQL 入库预演为 6 份文档、332 个结构段、348 个文本块。
5. 使用显式 `--confirm-write` 完成受审核政策重同步。

## 真实数据验证

| 检查项 | 结果 |
| --- | --- |
| documents | 6 |
| document_versions | 6 |
| document_sections | 332 |
| document_chunks | 348 |
| ingestion_runs | 6 |
| 文档信任组 | `active + approved + policy_compliance`：6 |
| 向量预演 | 348 个候选，0 个排除 |
| Milvus 集合 | `document_chunks_bge_small_zh_v1` |
| 向量记录 / 唯一 chunk ID | 348 / 348 |

## 本地 API 验证

为避免本地历史集合名干扰，验证进程临时使用 `MILVUS_COLLECTION=document_chunks_bge_small_zh_v1`；没有修改密钥或调用外部回答模型。

| 场景 | 结果 |
| --- | --- |
| `GET /search`，`GB 50180-2018` | HTTP 200，5 张依据卡 |
| `GET /hybrid-search`，居住区公共服务设施问题 | HTTP 200，`hybrid` 模式，5 张依据卡 |
| `GET /hybrid-search`，仅“第十条” | HTTP 200，`clarification_needed=true`，`keyword_only`；不猜测文件 |

## 代码验证

- `pytest`：77 passed。
- `ruff check src tests evals scripts`：通过。

## 已知配置待办（已关闭）

Git 忽略的本机 `.env` 曾含历史值 `MILVUS_COLLECTION=document_chunks_v1`，该文件受 Windows ACL 保护，当时的自动最小范围补丁被拒绝。本轮复核确认用户已手动改为 `MILVUS_COLLECTION=document_chunks_bge_small_zh_v1`，与 `.env.example`、代码默认值一致；集合名配置漂移待办关闭。集合名、嵌入模型与 512 维向量必须作为一个索引版本契约同步管理。

## 负向过滤验证（同日补充）

正向预演只证明合格资料能进入候选，还需证明不合格资料会被真实排除：

1. 临时将《中华人民共和国城乡规划法》置为 `review_status='unreviewed'`（该文档 70 条文本块）。
2. `milvus_cli --dry-run` 降为 `candidates: 278`（348 − 70），证明向量源 SQL 的 `active + approved + policy_compliance` 过滤是数据库层真实行为，而非仅单元测试断言。
3. 验证后恢复该文档为 `approved`，dry-run 复核回到 348，`eligible docs: 6`；数据库无残留变更。

## 死代码清理：移除未接线的 Redis 缓存（同日补充）

- 删除 `src/urban_renewal_agent/infrastructure/redis_cache.py`：该模块自初始骨架起存在，但从未被 API 运行时或任何应用服务引用，规格与架构文档亦无对应决策，违反“避免隐性决策”约定。
- 同步清理：`config.py` 移除 `redis_url` 字段与 `REDIS_URL` 读取；`tests/unit/test_api_health.py` 移除对应构造参数；`.env.example` 与本地 `.env` 移除 `REDIS_URL` 行。
- 后续如需缓存能力，按 Spec Coding 门槛先立规格再实现。清理后回归：77 passed、ruff 全部通过。

## 错误与处置

- 第一次 schema 只读查询因 PowerShell 与容器 shell 的引号转义失败，未修改数据库；随后用项目 PyMySQL 连接成功核对。
- 第一次 Milvus 数量查询读取了 `.env` 中的历史集合名，未修改 Milvus；随后以显式正确集合名验证 348 条唯一向量。
