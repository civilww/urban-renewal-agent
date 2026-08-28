# 受约束回答评测

这里保存可公开、可重复的最小评测集，用于验证系统是否遵守三项底线：检索状态正确、回答带可验证引用、引用的文件符合人工标注的线索。

## 题集边界

- `grounded_answer_cases.jsonl` 包含 6 道基于当前已入库公开资料的测试题。
- 它不把模型文本和唯一标准答案逐字比较，也不替代人工的法律或规划专业判断。
- 论文、案例和未审核资料不能作为政策口径依据。

## 两种运行方式

零费用预演（推荐先运行）：

    .\.venv\Scripts\python.exe evals\run_grounded_answer_eval.py --dry-run

该命令只读取并列出 6 道题，不连接 MySQL、Milvus 或 DeepSeek。

真实评测：

    .\.venv\Scripts\python.exe evals\run_grounded_answer_eval.py --run --output evals\results\grounded-answer-evaluation.json

真实评测会逐题调用已在本地 `.env` 配置的 DeepSeek，因此会产生 6 次模型调用费用。它输出不含 API Key 的 JSON 汇总；运行前需确认 MySQL、Milvus 和本地嵌入模型可用。

## 评测通过条件

- 实际状态与题目预期状态一致。
- `grounded` 回答必须含非空答案、依据卡和合法的 `chunk_id` 引用。
- `clarification_needed` 必须要求用户补充文件线索。
- `insufficient_evidence` 必须明确“无法确认”，且不能附带依据卡。
- 标注了文件标题线索的题目，至少一张依据卡必须命中该线索。


真实运行会逐题输出 `case_started` / `case_completed` 事件，并在开始及每题完成后更新 `--output` 指定的 JSON。只有 `run_state` 为 `completed` 的文件才可作为最终评测记录。

## 校准回归题集

`grounded_answer_calibration_cases.jsonl` 仅包含真实评测失败的两道题。代码和本地测试完成后，经用户确认可运行：

    .\.venv\Scripts\python.exe evals\run_grounded_answer_eval.py --cases evals\grounded_answer_calibration_cases.jsonl --run --output evals\results\grounded-answer-calibration.json

最多会发生 3 次模型调用：无效规范名应在模型前拒答；另一题只有首次漏引用时才产生一次修复重试。

## 结构化引用真实回归

结构化输出完成本地验证后，只重跑有效语义题 `calibration-002`，避免重复为已通过的无依据拒答付费。真实运行最多 2 次调用：

    .\.venv\Scripts\python.exe evals\run_grounded_answer_eval.py --cases evals\grounded_answer_calibration_cases.jsonl --run --output evals\results\grounded-answer-structured.json

注意：当前题集含两题；运行器会同时执行 `calibration-001`，但它应在模型前拒答。模型调用只可能来自 `calibration-002`。
