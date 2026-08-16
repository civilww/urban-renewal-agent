# Git 工作流

## 分支

- `main`：始终保持可运行、可演示。
- `feat/<scope>-<short-name>`：新功能，例如 `feat/ingestion-pdf`。
- `docs/<short-name>`：纯文档或规格修改。
- `fix/<short-name>`：缺陷修复。

单人开发也使用短分支：完成后自检、合并到 `main`，方便展示每一步演进。

## 提交规范

使用简洁的 Conventional Commits：

```text
docs: add storage and retrieval specification
feat(rag): add document metadata schema
test(rag): add policy retrieval evaluation cases
fix(ingestion): preserve pdf page locations
```

一次提交只做一件可理解的事。不得提交 `.env`、原始未授权资料、生成索引、密钥或本地缓存。

## 合并前检查

1. 对应 Spec 已确认，且已更新完成状态。
2. 测试与评测结果已记录。
3. README、架构图或 ADR 已反映改变。
4. `git status` 不包含不应提交的数据或密钥。
