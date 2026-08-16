# Urban Renewal Agent

Urban planning and design, which assist in generating urban design projects, should probably be paid a little less, right? (winking)

## 当前目标

用户提出一个城市更新问题，系统从已入库的公开政策与公文中检索依据，并返回带原文定位、版本与适用范围的答案。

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
5. `data/` 中未提交公司、客户或未授权材料。

## 当前入口

- [项目愿景](docs/product/vision.md)
- [首个功能规格：政策 RAG ](docs/specs/0001-policy-rag-mvp.md)
- [架构概览](docs/architecture/overview.md)
- [开发约定](AGENTS.md)
