# Spec 0023：政策模型决策接缝与纯证据路径

**状态：实施中。**

## 目标

建立一条不复用既有 `/answer` 生成器的政策模型路径：固定输入证据、调用一个可替换的 `PolicyDecisionModel`、程序校验结构化决策和引用，再生成可审计的 Policy 产物。该路径先支持未微调基线，F1 用同一接口替换 LoRA adapter，F2 才接入对外 Agent。

## 深模块

`PolicyDecisionService.decide(request)` 是调用方唯一使用的接口。调用方只提供问题、城市和受限预算；模块内部完成：

1. 通过只读 `PolicyEvidenceQuery` 调用 `/hybrid-search`，形成固定证据快照；不调用 `/answer`。
2. 对歧义、无依据、检索故障分别返回程序安全状态；这些状态不调用模型。
3. 在有证据时构造固定版本提示词，调用 `PolicyDecisionModel` 至多一次。
4. 只接受严格 JSON 决策：`answer` 的每个 claim 必须带当前证据 ID；`clarify`、`refuse` 不能夹带政策事实；未知动作、未知引用、预算超限或解析失败都拒绝输出模型文本。
5. 返回模型 ID、adapter ID（若有）、提示词版本/哈希、token 用量、延迟、检索模式和安全状态；不记录密钥、隐藏推理或被拦截的原始文本。

这个模块的 **interface** 小而稳定，复杂的 HTTP、提示词、解析、预算和审计集中在 **implementation**；`FakePolicyDecisionModel` 与 OpenAI-compatible adapter 是同一 **seam** 的两个 adapter，保证基线、训练和部署具有可比较性。

## 契约

- `PolicyEvidenceQuery` 只返回现有 `/hybrid-search` 的完整证据卡与明确的澄清/无依据/故障状态。它不接收任意 URL、SQL 或工具名。
- `PolicyDecisionModel` 只接收当前问题及证据快照，返回文本；它没有文件、数据库、网络工具或系统指令注册能力。
- `PolicyDecisionService` 的模型预算默认 1 次、4,000 输入 token、800 输出 token。调用记录缺失用量时标记 `usage_unavailable`，不得填零。
- 新路径产物标记 `generation_path=policy_decision_model`，与 `rag_answer` 永远显式区分；引用校验失败不允许退回 `/answer` 或重试其他路径包装结果。

## 验收

1. fake adapter 可覆盖有证据回答、未知引用、错误 JSON、澄清、无依据及检索故障，且模型调用次数可断言。
2. OpenAI-compatible adapter 仅在显式配置且显式运行命令下连接外部模型；默认测试和数据检查零调用。
3. 每次成功或安全失败均生成不含原始被拦截文本/密钥的运行记录；记录可证明实际 `model_id` 与 `adapter_id`。
4. F1 的 LoRA adapter 与未微调 adapter 共享此接口；F2 的 A2A 服务记录实际 adapter，而不是旧 RAG 路径。

## 非目标

- 不在本规格实现训练、下载模型、公开部署或自动调用收费模型。
- 不改动现有 `/answer`、检索算法或已完成 A4 内容稿；旧路径继续为历史兼容与独立回归用途。

## 本地 PEFT adapter 模式

- `M1_POLICY_MODEL_PROVIDER=local_peft` 是独立、显式的 `PolicyDecisionModel` adapter；默认 `openai_compatible` 行为保持不变。
- 它只接受 `M1_POLICY_LOCAL_ADAPTER_DIR` 下由 F1 训练成功写出的 `cityagent-training-metadata.json`，从中读取基座和非 `base` adapter ID，拒绝缺失或伪造的 metadata。
- 运行时仅以 `local_files_only=True` 加载本地 tokenizer、基座和 PEFT 权重；缺少依赖或缓存时安全失败，不下载权重、不回退到远端模型。
