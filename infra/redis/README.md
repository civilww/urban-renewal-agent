# Redis

Redis 仅缓存派生回答，默认键前缀为 `ura:answer:`，TTL 为 6 小时。

缓存失效不影响事实数据：系统将从 MySQL 和 Milvus 重新检索。首次开发必须使用一个专属、可清空的 Redis 数据库编号。
