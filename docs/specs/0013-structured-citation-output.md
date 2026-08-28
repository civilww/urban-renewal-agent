# 0013 结构化引用输出契约

## 目标

将受约束回答从“模型在自由文本中自行书写引用”改为“模型输出结构化观点与引用 ID，程序校验后统一渲染”，提升引用稳定性、可审计性和企业级可维护性。

## 用户场景

1. 用户询问已入库政策：模型返回多个观点，每个观点提供一个或多个本次允许的 `chunk_id`；系统验证后显示中文观点及引用。
2. 模型返回非 JSON、缺失引用字段或空观点：系统仅用同一批依据进行一次结构化格式修复。
3. 模型返回未知 `chunk_id`：系统立即拦截，不重试、不自动替换 ID。
4. 无依据、条款歧义、模型不可用时，保持既有安全分支，不调用或展示模型输出。

## 范围

1. 定义 `StructuredClaim`、`StructuredAnswer` 和校验结果数据契约。
2. 生成提示词要求模型只输出严格 JSON，不接受 Markdown 代码围栏、前后解释或自由文本。
3. 每项 `claims[]` 必须包含非空 `text` 与非空 `citation_ids[]`；所有 ID 必须属于本次依据卡。
4. 解析/格式问题（非 JSON、字段缺失、空列表、缺引用）允许一次同上下文 JSON 修复。
5. 未知引用 ID、模型不可用或二次校验失败时，返回 `citation_validation_failed`，不展示模型原文。
6. 校验通过后由程序渲染为每点末尾附 `〔chunk_id〕` 的中文展示文本。

## 非目标

- 不调用模型的 JSON Schema/Function Calling 专有接口；首版保持 OpenAI-compatible 供应商可替换性。
- 不从模型文本推断、补写或纠正引用 ID。
- 不改变检索门槛、条款歧义、资料不足和 MySQL 依据卡逻辑。
- 不将原始模型 JSON 或修复前文本暴露给 API 用户。

## 输入与输出

### 模型输出契约

```json
{
  "claims": [
    {
      "text": "可由依据确认的一项简明事实",
      "citation_ids": ["11111111-1111-1111-1111-111111111111"]
    }
  ]
}
```

### 解析与校验输出

- 有效：`StructuredAnswer`，包含 1 至 3 项观点及允许引用 ID；渲染为 `grounded`。
- 可修复：格式不合法或缺失引用；最多进行一次相同证据范围的修复。
- 不可修复：未知 ID 或第二次仍不合法；返回 `citation_validation_failed`。

## 验收标准

1. 合法 JSON 与允许 ID 被渲染为含 `〔chunk_id〕` 的 `grounded` 回答，模型调用 1 次。
2. 首次非 JSON、第二次合法 JSON 时为 `grounded`，模型调用恰为 2 次。
3. 首次缺失 `citation_ids`、第二次合法 JSON 时为 `grounded`，模型调用恰为 2 次。
4. 首次含未知 ID 时为 `citation_validation_failed`，模型调用恰为 1 次。
5. 第二次仍为非 JSON 或缺引用时为 `citation_validation_failed`，模型调用恰为 2 次。
6. 无依据仍为 `insufficient_evidence`，模型调用 0 次。
7. 所有单元测试、Ruff 和零模型调用的本地端到端检查通过；真实只重跑 calibration-002，需用户确认费用。

## 测试样例

| 场景 | 首次输出 | 修复输出 | 预期 |
|---|---|---|---|
| 合法结构化回答 | 合法 JSON + 允许 ID | 无 | grounded |
| 非 JSON | 自由文本 | 合法 JSON | grounded |
| 漏引用 | JSON 无 citation_ids | 合法 JSON | grounded |
| 编造 ID | JSON + 未知 ID | 无 | 拦截 |
| 二次失败 | 非 JSON | 非 JSON | 拦截 |

## 待确认事项

- 用户确认后，真实重跑 `calibration-002`；最多 2 次 DeepSeek 调用。
- 若纯提示词 JSON 仍不稳定，再评估供应商兼容的 JSON response format，但需增加版本能力探测与降级策略。
- 后续在 API 中可选择性提供结构化 `claims` 字段，供 PPT 生成器直接消费；首版保持现有展示输出不变。
