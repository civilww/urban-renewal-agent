# Milvus 语义检索真实验证（2026-08-18）

## 环境

- Milvus Docker：`milvus-etcd`、`milvus-minio`、`milvus-standalone` 已启动。
- 服务地址：`127.0.0.1:19530`。
- 数据库：`urban_renewal_agent`（由 repository 初始化）。
- collection：`document_chunks_bge_small_zh_v1`。
- 模型：`BAAI/bge-small-zh-v1.5`。
- 向量维度：512。
- 索引：`FLAT + COSINE`。

## 真实入库

1. MySQL 只读预演：348 个候选文本块，0 个排除项。
2. 所有候选均来自已审核入库的、现行有效的政策合规资料。
3. Milvus 可见记录数：348。
4. 可见记录的唯一 `chunk_id` 数：348。

Milvus 的物理段统计在一次探针 `upsert` 后曾显示 349；`flush` 后按主键可见记录与唯一主键均为 348，说明没有业务层面的重复记录。repository 已补充写后 `flush`，使后续批量任务在结束时即可查询。

## 真实语义查询与回查

查询：`居住区公共服务设施如何配置`

- Milvus 返回 3 个 `technical_standard` 候选，最高余弦相似度为 `0.7891`。
- 第一名命中的城市范围为 `全国`，符合上海项目同时检索全国上位依据的范围规则。
- 使用该命中的 `chunk_id` 在 MySQL 回查成功，取得文件、条款定位与原文片段。

## 结论

Milvus 只承担语义候选召回。任何向用户输出的政策结论仍必须使用返回的 `chunk_id` 回查 MySQL，并携带原文、文件版本、来源、适用地域与最后核验日期。

## 已知限制与下一步

- 当前 MySQL 事实库的审核门槛在入库前执行；`review_status` 与 `evidence_layer` 尚未持久化为 MySQL 字段。Demo 依靠该事实库的准入边界；企业版应将二者写入数据库形成双重审计。
- 当前 API 的 `GET /search` 仍是 MySQL 精确检索。下一阶段实现 MySQL + Milvus 的 RRF 混合排序与统一依据卡片，之后才接入受约束的大模型回答。
