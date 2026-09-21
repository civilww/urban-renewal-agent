# Urban Renewal Agent

这是一个围绕城市更新政策场景做的 Agent 后端项目。它从政策检索起步，后来把协调、政策分析、汇报生成和文件交付串成了一条可落地的服务链。

用户提出问题后，系统先从已审核的政策资料里找依据；需要出汇报时，Coordinator 会把整理后的结果交给 Report 服务，最后生成可下载的 PPT。模型负责组织和判断，政策事实仍然以检索结果为准。

## 已经做了什么

- 政策 RAG：支持关键词、语义和混合检索，回答附带原文位置、版本和适用范围。
- 多 Agent 协作：Coordinator、Policy、Report 三个服务通过 A2A 协作，各自保存任务状态，便于追踪问题出在哪一环。
- PPT 交付：只接收满足来源和状态要求的内容稿；生成后的文件会做哈希和结构检查。
- 训练准备：提供审核样例、数据校验和 LoRA 实验入口。训练模块默认不会下载模型或自动启动训练。

## 代码放在哪里

| 位置 | 内容 |
| --- | --- |
| `src/urban_renewal_agent/` | 领域模型、应用服务、A2A 接口与基础设施适配器 |
| `tests/` | 后端和服务边界的回归测试 |
| `docs/` | 规格、架构、决策和验证记录 |
| `infra/` | Compose、Dockerfile 和本地运行示例 |
| `scripts/` | 数据校验、PPT 处理、训练预演与环境检查 |
| `data/training/` | 可提交的训练样例与候选审核说明 |

## 从这里开始看

- [项目行动手册](docs/project/agent-backend-action-handbook.md)
- [A2A 协作规格](docs/specs/0019-m1-a2a-coordinator-policy-minimum.md)
- [PPT 交付规格](docs/specs/0021-a5-pptx-delivery.md)
- [本地开发说明](docs/project/local-development.md)

## 本地验证

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = "1"
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check src tests scripts
docker compose -f infra\compose.yaml config --no-interpolate -q
```

本仓库不包含密钥、本机数据库、运行日志或生成过程中的临时文件。
