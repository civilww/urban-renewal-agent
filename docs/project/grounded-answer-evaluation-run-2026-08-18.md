# 受约束回答真实评测记录

日期：2026-08-18

## 运行信息

- 题集：`evals/grounded_answer_cases.jsonl`（6 道公开问题）。
- 模型：本地 `.env` 配置的 DeepSeek `deepseek-chat`。
- 检索：MySQL 精确检索 + Milvus `document_chunks_bge_small_zh_v1`（512 维）+ RRF。
- 结果文件：`evals/results/grounded-answer-evaluation.json`。
- 结果文件状态：`completed`。

## 汇总

- 通过：4 / 6（66.7%）。
- 失败：2 / 6。
- 两个失败均为 `citation_validation_failed`：系统拦截了不满足合法 `chunk_id` 引用规则的输出，没有将其作为有依据的政策回答交付。

## 逐题结果

| ID | 问题 | 预期 | 实际 | 结果 |
|---|---|---|---|---|
| eval-001 | 居住区公共服务设施如何配置 | grounded | grounded | 通过 |
| eval-002 | GB 50180-2018 第十条 | grounded | grounded | 通过 |
| eval-003 | 第十条 | clarification_needed | clarification_needed | 通过 |
| eval-004 | 不存在的城市更新规范XYZ-999 | insufficient_evidence | citation_validation_failed | 失败 |
| eval-005 | 市级国土空间总体规划编制指南的发布文号是什么 | grounded | grounded | 通过 |
| eval-006 | 国土空间规划一张图实施监督信息系统技术规范主要服务什么 | grounded | citation_validation_failed | 失败 |

## 失败分析与后续改进

1. eval-004：无效规范名没有进入预期的“无法确认”分支，且返回了依据卡；需检查无依据阈值/关键词召回与拒答分支的优先级。
2. eval-006：已检索到候选后，模型输出没有通过 `chunk_id` 引用格式校验；需进一步收紧引用格式提示词，或在模型输出后增加可解释的引用修复/重试策略。

本轮不修改上述行为。它们将作为下一次“问答质量校准”功能的回归用例。
