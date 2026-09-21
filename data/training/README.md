# F0 政策 Agent 数据卡

`policy_training_examples.jsonl` 是 F0 的小型、人工审核种子集，不是完成的 LoRA 训练集，也不证明模型泛化能力。

- 每条记录遵循 `cityagent.policy-training-example.v1`，不含隐藏推理过程。
- `source_group` 是来源版本、近重复与问题家族的共同隔离键；校验器拒绝同组跨 `train`、`development`、`test`。
- 仅引用 `data/manifests/user-corpus-metadata-review.jsonl` 中标为 `approved` 的公开或已获授权资料，并原样记录文件 SHA-256、公开来源和审核日期。
- 测试 split 冻结后不得用于合成训练样例、选择训练轮次、调整提示词或选择 LoRA 参数。
- 当前样例只覆盖受控动作与安全边界，不能用于直接背诵政策文本；事实仍必须来自任务时的 RAG 证据快照。

零模型验证：

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
.\.venv\Scripts\python.exe scripts\validate_policy_training_data.py
```

该命令只读取 JSONL 并输出样例、split 与动作计数；不会调用模型、网络、数据库或训练作业。

真实链路无密钥预检：

真实训练（仅在人工审核数据达到门槛、已安装可选 `training` 依赖且明确授权后）使用：

```powershell
.\.venv\Scripts\python.exe scripts\prepare_lora_experiment.py --run-training --output-dir artifacts\adapters\policy-action-lora-v1
```


```powershell
.\.venv\Scripts\python.exe scripts\check_real_chain_readiness.py
```

该命令只输出共享令牌和专属模型配置是否存在，以及当前训练数据是否达到最小 split 门槛；它不输出或保存具体凭据，也不连接服务。

候选样例必须先放入 [candidates](candidates/README.md) 并由人工审核，再用提升命令生成新的训练 JSONL；不得把自动生成样例直接标为 `approved`。

详见 [F1/F2 本地验证记录](../../docs/project/f1-f2-local-verification-2026-09-19.md)。
