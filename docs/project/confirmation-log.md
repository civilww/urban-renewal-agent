# 需求确认记录

## 2026-08-16｜P0 数据与检索基础

用户确认采用以下默认方案：

- 本地单用户运行，不做 Web 界面。
- 首版资料输入：`.txt`、`.md`、`.pdf`、`.docx`、`.pptx`；旧式 `.doc`、`.ppt` 先转换。
- 使用已有的 MySQL、Redis、Milvus，但创建 Demo 专属资源。
- 后端采用 Python 3.10+、FastAPI、PyMySQL、redis-py、pymilvus。
- MySQL 管理规范基础知识、文档元数据与关键词检索；Redis 仅缓存；Milvus 保存可重建的文档向量。
- Milvus 数据库可先创建为空；向量集合需等 Embedding 模型与向量维度确定后创建。
- 首批基础知识卡不凭空编造，等公开规范资料到位后再录入带出处的样例。

该确认使 Spec 0002 可以进入实现阶段。后续规格以本确认记录和 ADR 0001 为准。
