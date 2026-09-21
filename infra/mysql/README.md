# MySQL

MySQL 是本项目的事实源：保存已审核文档的稳定元数据、版本、结构段、文本块、后续知识卡和引用记录。它特别适合精确查询文号、标准号、发布机关、日期、适用范围和条款定位；Milvus 负责语义召回，但不保存政策原文或版本事实。

## 初始化顺序

1. 在 MySQL 中创建隔离的 urban_renewal_agent 数据库。
2. 按顺序执行 migrations/001_initial_schema.sql 至 migrations/004_persist_document_review_metadata.sql。
3. 若服务器未启用 MySQL ngram 全文解析器，001 会失败。先记录环境差异，不要删除全文索引后静默继续。

## 本地连接配置

将 .env.example 复制为本地 .env，只在本机填写 MYSQL_HOST、MYSQL_PORT、MYSQL_DATABASE、MYSQL_USER 与 MYSQL_PASSWORD。 .env 不提交。

## 已审核政策资料入库

先执行预演。mysql_cli 的 plan 命令只校验审核清单和结构化资料，不会连接 MySQL。确认预演结果后，且仅在负责人明确同意的情况下，才运行 mysql_cli 的 write --confirm-write 命令。

写入以一份文档一笔事务为边界：成功时整份提交；SQL 失败时回滚主体数据，并写入一条失败的 ingestion_runs 记录。重复写同一已审核版本使用稳定 ID 和唯一键更新，不产生重复条目。

当前已完成真实 MySQL 写入：6 份已审核政策资料、332 个结构段、348 个文本块和 6 条成功运行记录。两份 research_strategy 资料保持 draft，不进入本轮政策库。详情见 docs/project/mysql-ingestion-verification-2026-08-17.md。

migration 004 已在真实环境验证：`review_status` 与 `evidence_layer` 持久化于 `documents`，只有 `active + approved + policy_compliance` 的资料可作为 Milvus 索引输入。

## 精确检索

本地 API 提供只读 GET /search。它通过文号、标准号、文件标题片段、条款号或原文关键词查找依据卡片；上海项目会合并检索上海市与全国资料。实际样例和行数见 docs/project/mysql-keyword-retrieval-verification-2026-08-18.md。
