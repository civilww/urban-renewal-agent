# 结构化引用输出：真实回归记录

日期：2026-08-19

## 运行信息

- 题集：`evals/grounded_answer_calibration_cases.jsonl`。
- 结果文件：`evals/results/grounded-answer-structured.json`。
- 结果文件状态：`completed`。
- 检索：MySQL + Milvus + BGE + RRF。
- 回答：DeepSeek 依据 Spec 0013 输出结构化 `claims/text/citation_ids` JSON，由本地程序校验并渲染。

## 结果

| ID | 预期 | 实际 | 结果 |
|---|---|---|---|
| calibration-001 | insufficient_evidence | insufficient_evidence | 通过 |
| calibration-002 | grounded | grounded | 通过 |

通过率：2 / 2。

## 结论

1. Spec 0012 的无依据门槛继续有效：无效规范名不会进入模型生成。
2. Spec 0013 的结构化引用输出解决了“一张图”题的自由文本漏引用问题：模型输出经逐项 ID 校验后成功渲染为可信回答。
3. 本轮只验证了此前失败的两题。完整 6 题评测仍需在结构化契约下重新运行，才能作为阶段 4 的完整回归结论。
