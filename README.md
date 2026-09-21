# Urban Renewal Agent

这是一个面向城市更新政策场景的后端项目。它把政策检索、带依据的回答、Agent 协作和汇报产物放在同一条链路里，目标是让结论有出处、任务有记录、结果能复核。

## 现在做到哪里了

政策 RAG 的基础闭环已经完成，历史 6 题真实验收通过。当前版本新增了 Coordinator、Policy 和 Report 三个协作服务，以及受控的 PPT 产物交付、训练数据审核流程和 LoRA 接入位置。

本地回归已通过 162 项测试。真实 A2A 到 PPT 的完整链路、训练数据扩充、基础模型与 LoRA 对照，以及最终 PPT 目检仍在等待标准本机配置和人工审核；仓库不会把这些待办写成“已完成”。

## 主要内容

- 政策 RAG：返回可追溯的原始依据、版本和适用范围；没有可靠依据时明确拒答或要求澄清。
- A2A 协作：协调、政策分析和汇报服务各自保存任务状态，保留来源链与失败状态。
- PPT 交付：仅接受已验证的内容稿，生成和下载都受文件名、哈希和状态校验保护。
- 训练准备：训练样例须经人工审核；LoRA 代码默认不下载模型、不启动训练，也不会替代 RAG 的事实依据。

## 目录

| 位置 | 用途 |
| --- | --- |
| `src/urban_renewal_agent/` | 后端领域模型、应用服务、A2A 与基础设施适配器 |
| `tests/` | 单元和服务边界回归测试 |
| `docs/` | 规格、架构、决策、验证记录与项目说明 |
| `infra/` | Compose、镜像与本地运行配置示例 |
| `scripts/` | 数据校验、PPT 处理、训练预演与就绪检查 |
| `data/training/` | 可提交的审核种子和候选审核说明 |
| `evals/` | RAG 历史评测集与运行说明 |

## 从哪里看起

- [项目行动手册](docs/project/agent-backend-action-handbook.md)
- [A2A 最小协作规格](docs/specs/0019-m1-a2a-coordinator-policy-minimum.md)
- [PPT 交付规格](docs/specs/0021-a5-pptx-delivery.md)
- [当前验收证据索引](docs/project/d0-evidence-index-2026-09-19.md)
- [本地开发说明](docs/project/local-development.md)

## 本地验证

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = "1"
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check src tests scripts
docker compose -f infra\compose.yaml config --no-interpolate -q
```

本仓库不提交密钥、本机数据库、运行日志或 PPT 构建中间文件。
