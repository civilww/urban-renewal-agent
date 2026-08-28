# MySQL 入库功能验证记录（2026-08-17）

## 验证范围

- 只构建并写入已审核政策资料。
- 使用项目虚拟环境 .venv 与 Python 3.10.9。
- 目标为本机隔离数据库 urban_renewal_agent。

## 自动化验证结果

| 检查项 | 结果 |
|---|---|
| 全量单元测试 | 21 passed |
| Ruff 静态检查 | All checks passed |
| 写入前 mysql_cli plan | 6 份文档、332 个结构段、348 个文本块 |

## 实际 MySQL 验证结果

- MySQL 版本：8.0.12；ngram 全文解析器可用。
- 已执行 migrations/001_initial_schema.sql 和 migrations/002_add_version_amendment_date.sql。
- documents：6 行。
- document_versions：6 行。
- document_sections：332 行。
- document_chunks：348 行。
- ingestion_runs：6 行，全部为 succeeded。
- 6 份资料均按审核清单写入全国适用范围。

## 已覆盖的风险

1. 仅 approved + policy_compliance 的资料可进入写入计划；研究资料与草稿资料被排除。
2. 审核清单、解析文档、文本块任一文件哈希不一致时，在连接数据库之前拒绝执行。
3. 条文标签（例如第十条）被写入结构段计划，和文档版本保持关联。
4. 单份文档写入成功时提交事务；SQL 失败时回滚主体写入，并记录失败入库运行。
5. 真实 MySQL 集成首次发现 ingestion_runs 外键顺序问题，已改为先写文档和版本、再创建运行记录；失败审计不再引用已回滚的版本。
