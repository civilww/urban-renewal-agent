# Spec 0006：已审核政策资料的 MySQL 正式入库

**状态：已确认**  
**优先级：P0**  
**依赖：Spec 0003、0004、0005**

## 1. 目标

将审核清单中已批准的政策合规层资料及其结构化文本块，事务性写入 MySQL，建立后续关键词检索和引用卡片的事实源。

## 2. 输入与范围

- 审核清单：`data/manifests/user-corpus-metadata-review.jsonl`。
- 文档/块草稿：`data/processed/20260817T034433Z/documents.jsonl`、`chunks.jsonl`。
- 仅接受 `review_status = approved` 且 `layer = policy_compliance` 的资料。
- 当前批准的全国层级资料以 `city = 全国` 写入；后续上海资料以 `city = 上海市` 写入。检索层将显式合并两种适用范围。
- 两篇研究资料本轮不写入 MySQL 政策库。

## 3. 写入映射

| 输入 | MySQL 表 | 写入内容 |
|---|---|---|
| 审核清单 | `documents` | 标题、类型、适用范围、发布机关、文号、来源、状态 |
| 审核清单 + 解析草稿 | `document_versions` | 文件名、哈希、MIME、发布/施行/失效日期 |
| 条文/页结构 | `document_sections` | 顺序、章/节标题、页码、条款号 |
| 文本块 | `document_chunks` | 原文、字符区间、版本与条款关联 |
| 本次过程 | `ingestion_runs` | 运行状态、解析器、错误信息 |

## 4. 安全与一致性

1. 默认 `--dry-run`，只生成写入计划和数量；只有 `--confirm-write` 才连接并写入 MySQL。
2. 在一笔事务中写入一份文档的文档、版本、条文、块与运行记录；任何 SQL 异常都整体回滚。
3. 使用稳定 ID 和 MySQL 唯一键执行 upsert；相同资料重复写入不会产生重复版本或重复块。
4. 写入前必须校验审核清单、文档草稿、块草稿的 `document_id` 和 `file_hash` 一致。
5. 不读取 MySQL 密码之外的敏感信息；连接参数只来自 `.env` / 环境变量，禁止提交。

## 5. 命令接口

```powershell
# 只预演：不连接数据库、不写数据
python -m urban_renewal_agent.ingestion.mysql_cli plan

# 真正写入：需本地 .env 已配置 MySQL
python -m urban_renewal_agent.ingestion.mysql_cli write --confirm-write
```

## 6. 验收标准

1. 当前 6 份批准的政策资料出现在写入计划；2 份研究资料不出现。
2. 任何 `draft` / `needs_source` 资料均无法进入写入计划。
3. 每个带 `第十条` 的块可追溯到其文件、版本和 `document_sections.clause_label`。
4. 同一写入计划重复执行不增加重复行。
5. 连接/SQL 失败时，事务回滚，`ingestion_runs` 有失败记录（在连接成功、事务开始之后）。
