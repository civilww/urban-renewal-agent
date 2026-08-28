# MySQL + Milvus RRF 混合检索真实验证（2026-08-18）

## 验证目标

证明用户问题可以经过 Milvus 语义召回，并由返回的 `chunk_id` 回查 MySQL，最终通过 `GET /hybrid-search` 返回完整、可引用的政策依据卡片。

## 环境

- MySQL：已入库的 6 份已审核全国政策资料、348 个文本块。
- Milvus：`urban_renewal_agent.document_chunks_bge_small_zh_v1`，348 个唯一 `chunk_id`。
- 嵌入模型：`BAAI/bge-small-zh-v1.5`，512 维。
- 融合方式：RRF，常量 `k = 60`。

## 真实接口调用

```text
GET /hybrid-search
query=居住区公共服务设施如何配置
city=上海市
limit=3
```

结果：

- HTTP 状态：`200`。
- `retrieval_mode`：`hybrid`。
- `clarification_needed`：`false`。
- 返回依据卡片数量：`3`。
- 首条结果：Milvus 语义命中后以 `chunk_id` 回查 MySQL，来自 `GB 50180-2018《城市居住区规划设计标准》`。
- 首条依据卡片包含：原文、页码、文件标题、标准号、发布机关、适用范围、状态、官方来源链接、发布日期、实施日期与最后核验日期。

## 可信性结论

向量相似度仅用于候选召回和排序；政策事实只来自 MySQL 回查的 `EvidenceCard`。因此 Milvus 不可用时系统会降级为 `keyword_only`，不会伪造语义结果；仅输入多文件共有的条款号时，系统仍先要求补充文件线索。

## 后续工作

- 建立小型人工评测集，校准 RRF 候选数量和排序效果。
- 设计基于混合依据卡片的“资料不足即拒答”模板。
- 将混合检索接入 Web Demo，再接入受约束的大模型回答。
