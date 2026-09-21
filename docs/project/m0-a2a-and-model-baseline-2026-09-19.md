# M0 A2A 与模型基线决策（2026-09-19）

## 已固定的互操作基线

- 协议：A2A `1.0`；客户端不得自动降级至 `0.3`。
- Python SDK：M1 安装 `a2a-sdk[fastapi]>=1.1.4,<1.2`，并以官方兼容测试验证
  A2A 1.0 的 HTTP+JSON/REST 绑定。
- 部署：仅本机 Compose 内部服务；不注册公网 Agent Card、不启用远端回调或注册中心。
- 鉴权：M1 的协调 Agent 与政策 Agent 使用独立的 `CITYAGENT_A2A_SHARED_TOKEN`
  环境变量，服务启动时缺失即拒绝跨 Agent 请求。密钥只存在本机未跟踪配置，示例文件
  留空。

该选择以 A2A 当前发布的 1.0 规范为准。规范要求 SDK 支持版本协商，并建议需要最新
特性的客户端避免静默降级；官方 Python SDK 声明其 `1.1.x` 实现了 1.0 的
HTTP+JSON/REST 服务端和客户端。

## M1 未微调模型基线

- 默认模型标识：`deepseek-flash`，通过现有 OpenAI 兼容端点以独立的
  `M1_POLICY_MODEL_*` 配置注入；不复用或修改现有 RAG 的 `LLM_*` 变量。
- 一次政策模型调用最多 4,000 输入 token、800 输出 token；每个政策子任务最多一次
  真实模型调用。调用记录保存模型标识、端点适配器、提示词版本、token 用量和可得费用。
- 初始模型调用只接受已核验的来源快照，且只能返回规格 0018 定义的结构化动作；任何
  未知工具、未知引用 ID、超预算或不可解析输出都由程序拒绝。

当前配置中的 `deepseek-chat` 已被上游宣布停止，因此 M1 不把它作为新的真实路径。
基于官方公开价格，最坏情况下的一次 4,000/800 token 调用按 cache-miss 输入和输出的
峰值价格估算约为 0.0022 美元；实际价格以调用时服务商账单为准。

## 本地候选（不作为 M1 默认）

本机检测到 6GB 显存。`Qwen/Qwen3-4B` 为 Apache-2.0 许可，可在后续 F0/F1 采用
量化运行时作本地对比基线；其下载、量化格式、推理运行时和实际显存余量仍须单独验收，
不得把“可下载”写成“已可用”。

## 参考

- A2A Protocol Specification 1.0：<https://a2a-protocol.org/latest/specification>
- A2A Python SDK compatibility：<https://github.com/a2aproject/a2a-python>
- DeepSeek models and pricing：<https://api-docs.deepseek.com/quick_start/pricing/>
- Qwen3-4B model card：<https://huggingface.co/Qwen/Qwen3-4B>
