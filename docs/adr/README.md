# 架构决策记录（ADR）

当一个选择会长期影响架构、数据安全、可维护性或评测方式时，创建一份 ADR。命名格式：`0001-short-title.md`。

每份 ADR 写清：背景、候选方案、决定、理由、影响与回滚条件。

## 当前 ADR

- [0001：本地单用户三层存储架构](0001-local-storage-architecture.md)（其中 Redis 缓存设想已由 0002 替代）
- [0002：当前 Demo 不引入 Redis 缓存](0002-no-redis-in-current-demo.md)
