# 结构化引用输出：本地验证记录

日期：2026-08-19

## 改动

- 模型回答必须是严格 JSON：`claims[].text` + `claims[].citation_ids[]`。
- 每条观点的 ID 必须属于本次 MySQL 回查的依据卡；程序验证后才渲染为 `〔chunk_id〕` 文本。
- 非 JSON、字段缺失、空引用可进行一次同依据范围的结构化修复；未知 ID 不重试并直接拦截。

## 本地验证

- 结构化引用定向单元测试：17 passed。
- 项目全量单元测试：75 passed。
- Ruff：`ruff check src tests evals` 通过。
- 真实 MySQL + Milvus + BGE、假结构化生成器端到端验证：`grounded`，5 张依据卡，渲染结果含标准 `〔chunk_id〕` 引用。

## 真实回归边界

仅重跑 `calibration-002`（“一张图”技术规范）。首次结构化生成 1 次；只有 JSON 不合法或缺引用时才追加 1 次修复，因此最多 2 次 DeepSeek 调用。无效规范名无需重跑，其模型前拒答已在 Spec 0012 真实回归中通过。
