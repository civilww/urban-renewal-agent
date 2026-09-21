# F1 候选样例审核队列

本目录只放 `cityagent.policy-training-candidate.v1` 候选样例，不能被 F0 validator 或 F1 训练入口直接读取。

候选必须与 F0 样例有相同的 `id`、split、来源快照、输入、期望和 provenance，并额外有：

```json
{
  "schema_version": "cityagent.policy-training-candidate.v1",
  "review": {
    "decision": "approved",
    "reviewer": "审核人",
    "reviewed_at": "2026-09-19"
  }
}
```

只有人工审核人明确设置 `decision=approved`，才可运行：

```powershell
.\.venv\Scripts\python.exe scripts\promote_reviewed_policy_training_candidates.py `
  --source data\training\candidates\reviewed.jsonl `
  --destination data\training\policy_training_examples_v2.jsonl `
  --audit-destination data\training\policy_training_examples_v2.promotion.json
```

提升过程拒绝覆盖训练输出或审核清单，并再次运行 F0 的审核、来源、split、引用及隐藏推理校验。自动生成或未审核候选不得进入训练集。

审核清单不复制问题、期望答案或证据正文；它只记录候选文件的 SHA-256、提升的样例 ID、split、来源组和人工审核人/日期。该清单只能证明“谁批准了哪一批候选”，不能替代数据质量、真实训练或模型评测证据。
