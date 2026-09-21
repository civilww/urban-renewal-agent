# Urban Renewal Agent

这是一个城市更新政策辅助项目。最早做的是政策 RAG：用户提问后，系统从政策资料中找到对应依据，再把条文位置、版本和适用范围一起返回。

现在项目已经扩展成一条完整的后端流程：Coordinator 负责接收任务和分发，Policy 服务负责政策分析，Report 服务负责整理汇报内容，最后由 PPT 服务生成文件。政策事实仍然来自检索结果，不靠模型凭空补全。

## 这版包含

- 关键词、语义和混合检索，以及带引用的政策回答。
- Coordinator、Policy、Report 三个服务之间的 A2A 协作和任务记录。
- 内容稿校验、PPT 生成和文件下载校验。
- 训练样例管理、数据校验和 LoRA 实验入口。

## 目录

| 位置 | 内容 |
| --- | --- |
| `src/urban_renewal_agent/` | 后端代码、A2A 接口和外部适配器 |
| `tests/` | 回归测试 |
| `docs/` | 规格、架构、决策和验证记录 |
| `infra/` | Compose、Dockerfile 和本地运行示例 |
| `scripts/` | 数据校验、PPT 处理和训练预演脚本 |
| `data/training/` | 训练样例与说明 |

## 建议从这里看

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
