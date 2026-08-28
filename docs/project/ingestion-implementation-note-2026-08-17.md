# 入库实现启动记录

- 用户确认开始实现本地文档入库模块。
- 资料目录当前含 8 份可用资料与 1 份伪 PDF；伪 PDF 不进入处理范围。
- 本阶段先实现无外部服务依赖的中间产物生成，待 `.env` 与 Embedding ADR 确认后再连接 MySQL/Milvus。
- 为保持项目可读性，代码将按 `domain`（模型）、`application`（用例）、`infrastructure`（解析器/文件输出）、`ingestion`（命令入口）分层。
