# MySQL 精确政策检索验证记录（2026-08-18）

## 范围

- 只读 MySQL 精确检索与 `GET /search` 接口。
- 支持标准号、文号、文件标题片段、条款号与原文关键词。
- 不使用 Milvus、Redis、LLM、论文策略或 PPT 功能。

## 数据完整性补充

- 已执行 `003_add_document_last_verified_at.sql`。
- 已重新同步 6 份已审核政策资料的 `reviewed_at` 字段。
- `documents.last_verified_at`：6 / 6 份资料均非空，值为 `2026-08-17`。
- 同步使用稳定 ID 更新既有记录，未新增重复的文档、版本、结构段或文本块。

## 自动化与真实验证结果

| 检查项 | 结果 |
|---|---|
| 全量单元测试 | `26 passed` |
| Ruff 静态检查 | `All checks passed!` |
| `GET /search?query=GB 50180-2018` | 精确命中标准号和最后核验日期 |
| `GET /search?query=中华人民共和国城乡规划法第十条` | 仅返回该法第十条 |
| `GET /search?query=第十条` | 返回 3 份候选，要求补充文件线索 |

## 最终 MySQL 核对

- `documents`：6 行。
- `document_versions`：6 行。
- `document_sections`：332 行。
- `document_chunks`：348 行。
- `ingestion_runs`：12 条成功记录（初次写入 6 条 + 审核日期同步 6 条）。

## 当前边界

- 命中结果是可溯源原文依据，不是模型生成的政策、审批或法律结论。
- 不支持未经审核的缩写词或同义词扩展，例如“控规办法”不会自动映射到完整文件名称。
- 下一步才是 Milvus 语义召回、关键词与向量融合、回答生成和评测。
