# 结构化引用输出：完整 6 题真实回归

日期：2026-08-19

## 运行信息

- 题集：`evals/grounded_answer_cases.jsonl`。
- 结果文件：`evals/results/grounded-answer-structured-full.json`。
- 结果文件状态：`completed`。
- 回答模式：Spec 0013 结构化 `claims/text/citation_ids` 输出，经程序校验后渲染。

## 结果

| ID | 预期 | 实际 | 结果 |
|---|---|---|---|
| eval-001 | grounded | grounded | 通过 |
| eval-002 | grounded | insufficient_evidence | 不通过 |
| eval-003 | clarification_needed | clarification_needed | 通过 |
| eval-004 | insufficient_evidence | insufficient_evidence | 通过 |
| eval-005 | grounded | grounded | 通过 |
| eval-006 | grounded | grounded | 通过 |

表面通过率：5 / 6。

## eval-002 诊断

`GB 50180-2018` 单独查询可精确命中，但组合为 `GB 50180-2018 第十条` 时返回 0 条。原因不是结构化引用输出，而是：

- “第十条”是法律、部门规章等条文结构的标签；
- 当前《城市居住区规划设计标准》入库文本没有 `第十条` 结构标签；
- 组合检索安全地同时要求标准号和条款标签，因而返回资料不足。

因此，eval-002 的 `grounded` 预期不适配当前真实标准结构。该题不应作为结构化引用失败处理。

## 推荐的评测修订

将 eval-002 替换为：`中华人民共和国城乡规划法第十条`，预期 `grounded`，标题线索为 `中华人民共和国城乡规划法`。

已完成零模型 MySQL 验证：该查询命中 1 条，标题与 `第十条` 条款标签均正确。用户确认后，再修改评测题集并仅重跑该题，完成有效的 6 题验收。
