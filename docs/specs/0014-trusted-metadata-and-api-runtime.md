# 0014 可信元数据持久化与 API 运行时复用

**状态：已确认（2026-08-24）**

## 目标

将资料的审核状态与证据层永久保存到 MySQL，并让 API 在一次服务生命周期中复用同一套检索与嵌入对象。这样既能保证新资料不会因代码默认值被误认为“可信”，也能避免 Web 请求重复初始化嵌入模型。

## 使用场景

1. 知识管理员将一份已审核政策资料写入 MySQL；其 `approved` 和 `policy_compliance` 标记可被后续索引审计。
2. 一份草稿、研究资料或未审核资料即使处于 `active` 状态，也不会进入 Milvus 索引输入。
3. 多次访问 API 时，服务复用同一个运行时容器；嵌入模型仍按首次实际语义查询时惰性加载。

## 范围

1. 新增 MySQL migration 004，在 `documents` 中持久化 `review_status` 和 `evidence_layer`。
2. 更新入库计划、MySQL 写入与向量源读取，使两个字段从审核清单写入并在 SQL 中过滤。
3. 将 FastAPI 的依赖组装改为应用生命周期内的一次性运行时容器。
4. 补充单元/API 生命周期测试，更新本地开发安装和验证说明。
5. 忽略本地浏览器/图表导出临时目录，防止其被 Git 误收录。

## 非目标

- 不新增 Web 页面、PPT、GIS 或权限产品功能。
- 不读取、删除或上传已有浏览器临时目录中的会话数据。
- 不自动合并远端分支，不自动执行真实模型调用。
- 不在未验证迁移结果前自动重建生产/共享索引。

## 数据契约

| 字段 | 表 | 合法值/默认值 | 用途 |
| --- | --- | --- | --- |
| `review_status` | `documents` | `approved`、`draft`、`unreviewed`；默认 `unreviewed` | 表示人工审核结果 |
| `evidence_layer` | `documents` | `policy_compliance`、`research_strategy`、`unclassified`；默认 `unclassified` | 区分政策依据与研究资料 |

Milvus 索引输入必须同时满足：`status = active`、`review_status = approved`、`evidence_layer = policy_compliance`。

## 验收标准

1. migration 004 使用保守默认值，不会把历史未知资料自动视为可信。
2. 已审核政策的元数据经入库写入 MySQL；向量读取端返回数据库实际值，不再写死。
3. 草稿、研究或未审核资料不出现在向量读取 SQL 的结果中。
4. 一个 FastAPI 生命周期只构建一个 API 运行时容器；其中嵌入器实例被 `/hybrid-search` 与 `/answer` 共用。
5. 健康检查不连接外部服务；缺少 MySQL 凭据时 API 仍返回明确 503。
6. 项目隔离环境中测试与 Ruff 检查通过。

## 测试样例

| 场景 | 预期 |
| --- | --- |
| 已审核、现行政策 | 进入向量索引输入 |
| `draft` 或 `research_strategy` | 不进入向量索引输入 |
| 多次健康检查 | 运行时工厂只执行一次 |
| 未配置 MySQL 凭据的 `/search` | 返回 503，不打开数据库连接 |