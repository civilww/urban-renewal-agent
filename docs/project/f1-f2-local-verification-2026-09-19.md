# F1–F2 本地验证记录（2026-09-19）

## 结论

F1 和 F2 的本地安全骨架已通过回归，但尚未进行真实未微调模型基线、真实 LoRA 训练或真实 LoRA adapter 调用。因此，本记录不能证明模型质量提升，也不能宣称已完成微调交付。

## F1：可复现实验预演

`scripts/prepare_lora_experiment.py` 会先复用 F0 审核/隔离 validator，再把样例转换为仅含问题、城市、允许工具、来源 ID/哈希和结构化动作的 SFT 记录。默认模式仅输出 `cityagent.lora-experiment.v1` 清单；清单记录数据和转换内容哈希、split 数、LoRA 参数和训练库状态。

当前审核种子集统计为：训练 2、开发 1、测试 1。F1 规定的最小门槛是 32/8/8，因此 `training_ready=false`；训练库、模型、GPU 和网络在此之前均不会加载。该限制是为了防止把四条种子样例包装成训练效果。

## F2：真实模型调用接缝

Policy Agent 默认保留 `rag_answer` 路径。只有设置 `M1_POLICY_GENERATION_PATH=policy_decision_model` 时，它才构造 F2 路径：只读 `/hybrid-search`、固定证据提示、最多一次专属 `M1_POLICY_MODEL_*` 调用、严格 JSON/引用校验，以及稳定的 A2A/A4 产物映射。

无效 JSON、未知引用、超预算和模型/证据服务故障均不会把原始模型文本写入任务或报告产物。运行记录仅保留 adapter/model 标识、提示词哈希、用量与安全状态。A4 只额外接受明确的 `policy_decision_model` 且仍要求 grounded、非空答案与来源快照。

## 已执行的本地验证

## F1：显式训练 runner

`--run-training --output-dir <新目录>` 已接入惰性 LoRA SFT runner：先检查数据门槛，再延迟导入训练依赖；成功后保存 adapter、tokenizer，以及含步数、训练损失、开发集数值指标和设备的审计元数据。测试 split 只用于排除计数，不会传给 trainer。

该入口尚未执行真实训练、下载基座模型或初始化 GPU；当前种子数据仍会在导入训练库前安全拒绝。

- F2 决策、adapter、任务接入和既有 M1 生命周期定向回归：18 项通过。
- F1 转换器与默认 CLI 预演：3 项通过；命令输出 `training_ready=false`，未加载训练库。
- 完整项目：145 项测试通过；静态检查通过；Compose `--no-interpolate` 配置通过；差异空白检查通过。

- 无密钥预检只检查共享令牌和专属模型配置是否存在，以及训练数据是否达到门槛；当前宿主进程为 token/model 均未配置、训练数据未达标，且未读取或输出凭据。

## 仍需具备的条件

1. 扩充并人工审核、按来源组隔离的训练/开发/测试数据，达到最小门槛后再创建离线训练作业。
2. 对相同基座完成真实未微调基线和 LoRA 对照，记录硬件、数据版本、失败样例与冻结测试集结果。
3. 在本地标准配置中提供 A2A 令牌和专属模型配置后，显式启用 F2 路径做一次受控真实联调；记录实际 adapter ID，不能用旧 RAG 回答或 fake 输出替代。
4. 完成 A5 worker 启动和人工逐页预览检查，才可宣称端到端 PPT 文件交付验证完成。

## F2：本地 PEFT adapter 接入

新增 `local_peft` 提供方，沿用已有 `PolicyDecisionModel` 接缝。它在实际任务前验证 F1 训练元数据，在唯一加载点才惰性导入 PEFT/Transformers，并只使用已缓存的本地权重；不会把环境中的任意 adapter 名称当成训练产物。

Policy Compose 服务改用专用镜像安装 `a2a,training` 可选依赖，并将可配置的 adapter 宿主目录只读挂载到 `/opt/policy-adapters`。本轮没有构建镜像、加载权重、使用 GPU、调用模型或发送 A2A 任务。
