# Urban Renewal Agent

面向上海城市更新场景的、可溯源的大模型应用 Demo。

阶段 4“可溯源问答”已完成：6 题真实验收全部通过。2026-08-24 启动的可信性与运行硬化（审核元数据持久化、向量索引真实过滤、API 运行时复用）已于 2026-08-27 完成真实验证。下一步按计划进入阶段 5 Web Demo，先确认 `urban-renewal-agent-demo/06-open-decisions.md` 中的关键决策。

## 当前目标

先实现 **政策 RAG 最小闭环**：用户提出一个城市更新问题，系统从已入库的公开政策与公文中检索依据，并返回带原文定位、版本与适用范围的答案。

论文策略库、项目资料库、PPT 生成和 GIS 分析均为后续阶段；在当前阶段不实现。

## 目录导航

| 目录 | 职责 |
|---|---|
| `docs/` | 产品、规格、架构、决策与研究记录；所有开发从这里开始 |
| `apps/` | 用户界面应用 |
| `services/` | API、检索服务与 Agent 编排 |
| `packages/` | 可复用领域模型、RAG 能力与数据契约 |
| `data/` | 不可提交的原始资料与可提交的脱敏样例说明 |
| `evals/` | RAG 评测集、评测脚本与结果 |
| `tests/` | 自动化测试 |
| `scripts/` | 导入、构建、维护脚本 |
| `infra/` | 环境与部署配置 |

## 开发规则

1. 先写并确认 `docs/specs/` 中的规格，再实现功能。
2. 一个功能必须有输入、输出、边界、验收标准和测试样例。
3. 政策类回答必须提供可访问的原始依据；无可靠依据时明确说明。
4. 任何架构选择记录在 `docs/adr/`，避免“隐性决策”。
5. `data/` 中不提交实习公司、客户或未授权材料。

## 当前入口

- [项目愿景](docs/product/vision.md)
- [首个功能规格：政策 RAG 最小闭环](docs/specs/0001-policy-rag-mvp.md)
- [已审核资料 MySQL 入库规格](docs/specs/0006-mysql-approved-ingestion.md)
- [MySQL 本地使用说明](infra/mysql/README.md)
- [最近一次入库预演验证](docs/project/mysql-ingestion-verification-2026-08-17.md)
- [MySQL 精确检索规格](docs/specs/0007-mysql-keyword-retrieval.md)
- [MySQL 精确检索验证](docs/project/mysql-keyword-retrieval-verification-2026-08-18.md)
- [Milvus 语义检索规格](docs/specs/0008-milvus-semantic-retrieval.md)
- [Milvus 本地使用说明](infra/milvus/README.md)
- [Milvus 真实验证](docs/project/milvus-semantic-retrieval-verification-2026-08-18.md)
- [RRF 混合检索规格](docs/specs/0009-hybrid-retrieval-rrf.md)
- [RRF 混合检索真实验证](docs/project/hybrid-retrieval-verification-2026-08-18.md)
- [受约束回答规格](docs/specs/0010-grounded-policy-answer.md)
- [受约束回答安全验证](docs/project/grounded-answer-safety-verification-2026-08-18.md)
- [DeepSeek 本地配置](docs/project/deepseek-local-setup.md)
- [受约束回答评测集与运行方式](evals/README.md)
- [受约束回答真实评测结果（4/6 通过）](docs/project/grounded-answer-evaluation-run-2026-08-18.md)
- [问答质量校准规格](docs/specs/0012-answer-quality-calibration.md)
- [问答质量校准本地验证](docs/project/answer-quality-calibration-local-verification-2026-08-18.md)
- [问答质量校准真实回归（1/2 通过）](docs/project/answer-quality-calibration-run-2026-08-19.md)
- [结构化引用输出规格](docs/specs/0013-structured-citation-output.md)
- [结构化引用本地验证](docs/project/structured-citation-output-local-verification-2026-08-19.md)
- [结构化引用真实回归（2/2 通过）](docs/project/structured-citation-output-run-2026-08-19.md)
- [结构化引用完整回归（5/6；含 eval-002 题目适配诊断）](docs/project/structured-citation-output-full-evaluation-2026-08-19.md)
- [eval-002 评测基线修订记录](docs/project/eval-002-baseline-revision-2026-08-19.md)
- [阶段 4 最终验收（6/6 通过）](docs/project/phase-4-final-acceptance-2026-08-19.md)
- [可信元数据与 API 运行时硬化规格](docs/specs/0014-trusted-metadata-and-api-runtime.md)
- [硬化真实验证（2026-08-27）](docs/project/trusted-metadata-runtime-real-verification-2026-08-27.md)
- [架构概览](docs/architecture/overview.md)
- [开发约定](AGENTS.md)
