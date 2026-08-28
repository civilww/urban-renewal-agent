# 0008 Milvus 语义检索与向量索引

## 目标

为城市更新资料库增加本地中文语义检索能力。用户使用自然语言提问时，系统能够从**已审核且现行有效的政策合规资料**中召回最相关的文本块，并返回能回查 MySQL 的 `chunk_id`。

## 使用场景

- 用户提问“居住区公共服务设施应该如何配置”，系统可召回语义相关的条文，而不局限于关键词完全一致。
- 用户提问“第十条规定了什么”，仍由已有 MySQL 精确检索优先处理；Milvus 不负责消除法规名歧义。
- 后续混合检索将融合 MySQL 的精确命中与 Milvus 的语义召回；本规格不实现融合排序或大模型回答。

## 范围

1. 定义向量记录、索引计划和语义命中结果的数据契约。
2. 使用可替换的嵌入器接口；生产实现使用 `BAAI/bge-small-zh-v1.5`，固定 512 维。
3. 创建/校验 Milvus collection，采用 `FLAT + COSINE` 索引。
4. 仅允许满足下列条件的文本块进入索引：`active`、`policy_compliance`、其所在文档已审核。
5. 搜索结果只保存定位信息与相似度；条文原文、版本、审核信息仍由 MySQL 回查。
6. Milvus 不可用时，调用层给出可识别的降级错误，以便 API 继续提供 MySQL keyword-only 检索。

## 非目标

- 本阶段不调用 LLM、不生成答案或 PPT。
- 不索引草稿、论文、研究材料或未审核资料。
- 不迁移或复制 MySQL 的完整原文至 Milvus。
- 不实现 MySQL + Milvus 的 RRF 融合排序。
- 不在尚未确认服务可用时下载模型或写入现有文本块。

## 数据契约

Milvus collection 使用 `document_chunks_bge_small_zh_v1`；若环境变量指定其他集合名，仍须使用相同 schema。

### 运行时集合一致性

集合名与嵌入模型、向量维度共同构成索引版本契约。运行查询的 `MILVUS_COLLECTION` 必须与已实际写入、且维度为 512 的集合一致；若本地旧 `.env` 指向历史集合，调用应通过进程级环境变量明确选择当前集合，不能静默把“集合不存在”当作无依据。

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `chunk_id` | VARCHAR 主键 | 与 MySQL `document_chunks.id` 完全一致 |
| `document_id` | VARCHAR | 用于按文件过滤 |
| `document_version_id` | VARCHAR | 用于按版本过滤 |
| `city` | VARCHAR | 可选城市范围过滤 |
| `document_type` | VARCHAR | 资料类型 |
| `document_status` | VARCHAR | 只允许 `active` |
| `embedding` | FLOAT_VECTOR(512) | BGE 中文语义向量 |

检索度量：`COSINE`。首版索引类型：`FLAT`，因为 Demo 的文本块数量很小，结果精确且便于解释；企业级规模可升级为 HNSW。

## 输入与输出

### 索引输入

- 来自 MySQL 的文本块，且包含文本、块 ID、文档 ID、版本 ID、城市、资料类型、状态与审核标识。
- 嵌入器返回长度为 512 的浮点数向量。

### 索引输出

- `VectorIndexPlan`：准备写入的记录数、记录列表和被排除记录的原因统计。
- 写入成功后，每条向量可由 `chunk_id` 回查 MySQL 原文。

### 搜索输入

- `query: str`：非空自然语言查询。
- `limit: int`：返回数量，必须大于 0。
- 可选过滤器：城市、资料类型、文档 ID。

### 搜索输出

- `VectorHit` 列表：`chunk_id`、`score` 与必要的定位字段。

## 验收标准

1. `BAAI/bge-small-zh-v1.5` 的向量维度固定为 512，任何不一致的向量被拒绝写入。
2. 草稿、论文或非 `policy_compliance` 资料不产生待入库向量记录。
3. collection schema 包含上述字段，metric 为 COSINE，索引为 FLAT。
4. 使用模拟 Milvus 客户端的测试能验证建表、写入、查询参数和返回映射。
5. 所有返回的 `chunk_id` 可作为 MySQL `document_chunks.id` 的回查键。
6. Milvus 连接/查询失败时不会伪造语义结果，调用层可降级到关键词检索。

## 测试样例

| 输入 | 预期 |
| --- | --- |
| 已审核、`active`、`policy_compliance` 的条文块 | 出现在索引计划中 |
| `draft` 论文块 | 被排除，原因可追溯 |
| 511 维向量 | 抛出维度错误，不写入 Milvus |
| 查询“15 分钟生活圈配套设施” | 由嵌入器生成一个 512 维查询向量，再调用相似度搜索 |
| Milvus 无法连接 | 返回明确的基础设施错误，API 可只使用 MySQL 结果 |

## 待确认事项

- 在真实写入前确认本机 Milvus 服务运行于 `127.0.0.1:19530`。
- 在真实嵌入前经用户确认下载 `sentence-transformers` 及 BGE 中文模型。
- MySQL 读取端需要提供符合本数据契约的“待索引文本块”查询。

### 审核元数据持久化

MySQL 的 `documents` 表必须持久化 `review_status` 与 `evidence_layer`，不能由向量读取代码推断或写死。默认值分别为 `unreviewed` 和 `unclassified`；只有同时满足 `status = active`、`review_status = approved`、`evidence_layer = policy_compliance` 的文本块可成为 Milvus 索引输入。迁移由 `004_persist_document_review_metadata.sql` 提供，现有已批准资料须经受控重同步后才恢复进入索引。