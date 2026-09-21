# 0010 受约束政策回答与引用校验

> **当前适用说明：** 本规格的“模型自由文本括号引用”设计已由 Spec 0013 的严格 JSON `claims[].citation_ids[]` 契约替代；其他检索边界与安全状态仍有效。

## 目标

在 MySQL + Milvus 混合检索之上增加受约束的自然语言回答。模型只能依据已回查的 MySQL `EvidenceCard` 组织回答；当资料不足、法规条款有歧义、模型未配置或引用不合格时，系统不得输出模型生成的事实性结论。

## 用户场景

1. 用户问“居住区公共服务设施如何配置”：系统先检索依据，再生成带 `〔chunk_id〕` 的简明回答和完整依据卡片。
2. 用户只问“第十条规定什么”：系统保持澄清状态，提示补充文件线索，不调用模型。
3. 检索没有可核验依据：系统返回“无法确认”和建议补充的资料，不调用模型。
4. 模型输出未携带合法引用，或引用了不在上下文中的 `chunk_id`：系统拦截输出，不将该文本交给用户。
5. 未配置模型 Key 或模型服务故障：系统保留混合检索依据，明确提示“模型不可用”，不伪造回答。

## 范围

1. 定义受约束回答请求、状态、引用校验与输出数据契约。
2. 将混合检索卡片编译为带允许引用 ID 的模型提示词。
3. 提供 OpenAI-compatible 模型适配器，可配置 OpenAI、DeepSeek、通义等兼容接口。
4. 校验模型回答中的 `〔chunk_id〕` 或 `[chunk_id]` 引用格式与允许范围。
5. 新增只读 `GET /answer`；保留 `/search` 与 `/hybrid-search` 不变。

## 非目标

- 不将模型回答视为政策、法律或审批结论。
- 不做多轮对话记忆、工具调用、自动补充外网资料、PPT 生成或论文策略生成。
- 不通过“看起来合理”的模型文本弥补资料缺口。
- 不在项目代码或 Git 中保存真实 API Key。

## 输入与输出

### 输入

```text
query: 用户问题
city: 项目城市，默认上海市并合并全国依据
limit: 最大依据数量，范围 1 至 5
```

### 输出

```text
status: grounded / clarification_needed / insufficient_evidence /
        model_unavailable / citation_validation_failed
answer: 可展示的安全文本；仅 grounded 时为模型回答
message: 状态说明与资料缺口
citations[]: 完整 MySQL 依据卡片
retrieval_mode: hybrid / keyword_only
```

## 核心规则

1. 只能将 `HybridSearchResult.matches[].evidence` 放入提示词；提示词中明确禁止使用上下文外知识。
2. 每个模型回答必须至少包含一个合法的 `〔chunk_id〕` 或 `[chunk_id]`；否则拦截。
3. 所有出现的引用 ID 必须属于本次提供的依据卡；任何未知 ID 均导致校验失败。
4. `clarification_needed` 或无依据时不调用模型。
5. 模型服务未配置/失败时，不返回其原始文本；状态为 `model_unavailable`，并保留可查看的依据卡。
6. 输出始终附带 MySQL 依据卡中的来源、版本、地域和最后核验日期。
7. OpenAI-compatible 请求只在实际调用 `/answer` 且配置完整时发生；测试使用 fake generator。

## 验收标准

1. 回答提示词只含本次检索到的依据和允许的 `chunk_id`。
2. 合法引用回答返回 `grounded`，并暴露对应依据卡。
3. 缺少引用或包含未知引用 ID 的回答返回 `citation_validation_failed`，原模型文本不泄露。
4. 多文件条款歧义与无依据情况均不调用 generator。
5. 无模型配置时 API 以 `model_unavailable` 安全返回，仍保留已检索依据。
6. API Key 只从本地 `.env` 或系统环境读取，绝不回显或写入日志。

## 测试样例

| 情况 | 检索结果 | 模型输出 | 预期 |
| --- | --- | --- | --- |
| 已有依据 | 卡片 A | `……〔A〕` | `grounded`，返回 A |
| 已有依据 | 卡片 A | 无引用文字 | `citation_validation_failed` |
| 已有依据 | 卡片 A | `……〔未知 ID〕` | `citation_validation_failed` |
| 条款歧义 | 需澄清 | 不调用 | `clarification_needed` |
| 无依据 | 空 | 不调用 | `insufficient_evidence` |
| 模型未配置 | 卡片 A | 发生配置错误 | `model_unavailable` |

## 待确认事项

- 真实模型供应商、模型名称、预算上限与是否使用本地模型。
- 首个评测集的标准问题、人工参考答案和引用要求。
- Web Demo 中引用卡片与模型回答的展示样式。
