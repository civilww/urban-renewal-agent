# 阶段 4 最终验收：可溯源问答

**日期：** 2026-08-19  
**结论：** 通过，6/6。

## 验收结果

| 案例 | 预期 | 实际 | 结果 |
| --- | --- | --- | --- |
| eval-001：居住区公共服务设施配置 | grounded | grounded | 通过 |
| eval-002：《城乡规划法》第十条 | grounded | grounded | 通过 |
| eval-003：仅问“第十条” | clarification_needed | clarification_needed | 通过 |
| eval-004：不存在的规范 | insufficient_evidence | insufficient_evidence | 通过 |
| eval-005：市级国土空间总体规划编制指南文号 | grounded | grounded | 通过 |
| eval-006：“一张图”技术规范主要服务什么 | grounded | grounded | 通过 |

完整结果：[grounded-answer-final-retry-2026-08-19.json](../../evals/results/grounded-answer-final-retry-2026-08-19.json)。在控制台回传显示不完整时，结果文件一度处于 `running` 且保存了前 5 题；之后完整运行正常落盘为 `completed, 6/6`。第 6 题还单独补跑 1/1 通过，验证了增量结果的可核查性。

## 本次发现的真实问题

第一次最终运行得到 3/6，原因不是检索逻辑或模型质量，而是本机旧环境变量将 Milvus 集合指定为不存在的 `document_chunks_v1`；真实索引是 `document_chunks_bge_small_zh_v1`。系统按设计降级为 MySQL keyword-only 并拒答，因此没有生成无依据内容。

后续以**进程级** `MILVUS_COLLECTION=document_chunks_bge_small_zh_v1` 重跑，不读取或修改 `.env`，最终得到 6/6。Spec 0008 已补充集合名、嵌入模型与向量维度必须共同版本化的约束。

## 同步验证

- 零费用预演：6 个案例均可加载；
- 自动化测试：75 passed；
- Ruff：`ruff check src tests evals` 通过；
- 未修改 `data/raw/`、数据库、Milvus 索引或 `.env`；
- 阶段 4 后不新增 Web、PPT、论文或 GIS 功能。