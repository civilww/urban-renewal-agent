# 问答质量校准：真实两题回归记录

日期：2026-08-19

## 运行边界

- 题集：`evals/grounded_answer_calibration_cases.jsonl`。
- 检索：MySQL + Milvus + BGE 512 维 + RRF。
- 结果：`evals/results/grounded-answer-calibration.json`，`run_state=completed`。
- 无效规范名在模型前拒答；“一张图”题首次输出缺引用后，按 Spec 0012 进行一次同依据范围的修复重试。

## 结果

| ID | 预期 | 实际 | 结论 |
|---|---|---|---|
| calibration-001 | insufficient_evidence | insufficient_evidence | 通过 |
| calibration-002 | grounded | citation_validation_failed | 失败 |

通过率：1 / 2。

## 结论

1. 0.70 语义证据门槛生效：无效规范名不再因低分近邻获得依据，也没有进入模型生成。
2. “一张图”问题的检索路径已恢复，但 DeepSeek 在首次生成和一次同证据格式修复后仍未输出合法 `chunk_id`；系统按安全规则拦截，未交付未经引用校验的答案。
3. 下一次改进不能继续仅靠自由文本提示词。应评估“结构化引用输出契约”：让模型输出固定 JSON 结构（观点与引用 ID 分离），程序验证后再渲染为文本；仍须保留未知 ID 拦截与无依据拒答。
