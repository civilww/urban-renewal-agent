# Milvus

Milvus 只保存可由 MySQL 文档分块重建的向量和检索过滤字段。

- 目标数据库：`urban_renewal_agent`
- 目标集合：`document_chunks_v1`
- 初始状态：空集合

向量维度依赖最终选定的 Embedding 模型，因此在该模型被记录为 ADR 前，不创建集合。先创建 Milvus 数据库即可；集合和索引由后续初始化脚本一次性创建。
