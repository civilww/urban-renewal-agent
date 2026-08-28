# 0009 MySQL + Milvus 混合检索（RRF）

## 目标

将 MySQL 的精确政策依据检索和 Milvus 的中文语义召回融合为一个统一、可溯源的候选列表。每条结果必须仍是可由 MySQL `chunk_id` 回查的 `EvidenceCard`，不允许把向量库元数据单独作为政策依据输出。

## 用户场景

1. 用户输入 `GB 50180-2018 第十条`：MySQL 精确定位应处于前列，Milvus 只作为补充。
2. 用户输入“居住区公共服务设施如何配置”：Milvus 召回语义相关条文，随后从 MySQL 补齐完整依据卡片。
3. 用户只输入 `第十条`：沿用 MySQL 的歧义规则，要求补充文件名、文号或标准号；不得用语义检索猜测法规。
4. Milvus 不可用：仍返回 MySQL 精确检索结果，并明确本次为关键词降级结果。

## 范围

1. 定义混合请求、融合命中和响应的数据契约。
2. 对 MySQL 结果与 Milvus 结果使用 Reciprocal Rank Fusion（RRF）排序。
3. 根据 Milvus 返回的 `chunk_id` 从 MySQL 回查完整 `EvidenceCard`。
4. 新增只读 `GET /hybrid-search`；保留现有 `GET /search` 行为不变。
5. 使用 RRF 常量 `k = 60`，每个候选来源的名次从 1 开始。

## 非目标

- 不调用 LLM、不生成政策结论、策略或 PPT 内容。
- 不修改 Milvus collection、MySQL 政策原文或审核数据。
- 不做 cross-encoder 重排序、查询改写、同义词扩展或 Redis 缓存。
- 不把仅由论文或草稿资料支持的内容混入政策依据。

## 输入与输出

### 输入

```text
query: 用户自然语言问题、文件线索、文号、标准号或条款号
city: 项目城市，默认上海市；检索范围自动包含全国
limit: 最终返回依据卡片数，范围 1 至 10
```

### 输出

```text
query: 原问题
clarification_needed: 是否需补充文件线索
retrieval_mode: hybrid 或 keyword_only
message: 结果、资料缺口或降级说明
matches[]:
  - evidence: 完整 MySQL 依据卡片
    rrf_score: 融合排名分
    matched_by: keyword / semantic（可同时存在）
```

## 核心规则

1. 先执行 MySQL 精确检索。若其返回条款歧义，则直接返回澄清提示，不调用语义检索。
2. MySQL 与 Milvus 均使用“项目城市 + 全国”的范围；只保留 `active` 资料。
3. Milvus 命中必须用 `chunk_id` 在 MySQL 回查成功后才可加入结果。
4. RRF 分数为每个来源 `1 / (60 + rank)` 的累加；同一 `chunk_id` 在两侧均命中时获得累加分。
5. 融合的并列项先按关键词名次、再按语义名次、最后按 `chunk_id` 稳定排序。
6. Milvus 故障不能伪造语义结果，返回 `keyword_only`；MySQL 无可核验依据时仍必须输出“无法确认”。
7. API、MySQL repository 和 Milvus repository 全程只读。

## 验收标准

1. 同时出现在关键词和语义结果的 `chunk_id` 排名高于只命中一侧的同等级候选。
2. 语义命中在输出前均被 MySQL 回查为带版本、来源、适用范围和核验日期的依据卡片。
3. `第十条` 多文件歧义时 `clarification_needed=true`，并且不调用 Milvus。
4. Milvus fake 失败时仍能返回 MySQL 精确依据，响应明确为 `keyword_only`。
5. 无任一来源依据时返回“无法确认”，不生成事实性回答。
6. 现有 `/search` API 的响应不改变；新增 `/hybrid-search` 可独立复现。

## 测试样例

| 输入 | MySQL | Milvus | 预期 |
| --- | --- | --- | --- |
| `GB 50180-2018 第十条` | 命中 A | 命中 A、B | A 的 RRF 分累加，位于 B 前 |
| `居住区公共服务设施如何配置` | 无精确命中 | 命中 C | 用 C 的 `chunk_id` 回查后返回完整依据卡片 |
| `第十条` | 多文件候选、需澄清 | 不调用 | 保留澄清提示，不猜测 |
| 任意问题 | 命中 A | 服务故障 | 返回 A，模式为 `keyword_only` |
| 不存在的问题 | 无 | 无 | 返回“无法确认” |

## 待确认事项

- 下一阶段按小型人工评测集校准 RRF 常量、候选数量和混合检索阈值。
- 是否将 `matched_by` 与 RRF 分数直接展示给最终用户，或只写入调试/审计记录。
- 接入 LLM 前，需要先定义“依据不足时拒答”的回答模板与评测标准。
