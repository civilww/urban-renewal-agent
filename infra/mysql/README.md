# MySQL

MySQL 是文档、知识卡、引用、导入记录和查询审计的事实源。

1. 在本地 `.env` 填写隔离数据库的连接信息。
2. 创建 `urban_renewal_agent` 数据库后，执行 `migrations/001_initial_schema.sql`。
3. 若 MySQL 未启用 `ngram` 全文解析器，迁移会失败；不要删掉全文索引后静默继续，而是先记录环境差异并决定替代方案。

实际迁移脚本将在数据库连接规格和样例知识卡规格确认后添加。
