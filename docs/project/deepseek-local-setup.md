# DeepSeek 本地模型配置

本项目的受约束回答模块使用 OpenAI-compatible 接口。首版推荐 DeepSeek 的 `deepseek-chat`：响应速度和成本更适合求职 Demo，且所有生成结果仍须经过本项目的引用校验。

## 1. 创建密钥

在 DeepSeek 开放平台创建 API Key。密钥只保存在本机 Git 忽略的 `.env` 文件中，不要粘贴到聊天、代码、文档或 Git 提交里。

## 2. 配置本地 `.env`

在项目根目录的 `.env` 中填写或更新以下三行：

```env
LLM_API_KEY=你的DeepSeek密钥
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-chat
```

`LLM_BASE_URL` 不要额外加 `/chat/completions`，因为程序会自动拼接该路径。

## 3. 安全验证

启动 API 后访问：

```text
GET /answer?query=居住区公共服务设施如何配置&city=上海市&limit=3
```

预期：

- `status = grounded`
- `answer` 中出现一个或多个 `〔chunk_id〕` 或 `[chunk_id]`
- `citations` 中存在完整 MySQL 依据卡片

若模型没有引用、引用了未知 ID、条款有歧义或检索无依据，系统会拦截模型文本并返回相应状态。这是预期的可信生成行为。

## 4. 成本控制建议

- 首版保留 `limit=3`，减少上下文长度。
- 程序已固定 `temperature=0`，降低表达漂移。
- 不要将未经审核的公司资料放入当前 Demo 数据库。
- 之后需要较强推理时，再单独评估 `deepseek-reasoner`，不要直接替换首版模型。
