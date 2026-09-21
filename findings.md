## 2026-09-19：F1 实验入口约束

- F0 当前只有四条经审核的种子样例，足以验证训练数据转换、split 选择、训练配置冻结与产物审计，绝不足以证明或启动有意义的 LoRA 训练。
- F1 必须使用可选惰性依赖；默认只做预演和清单生成，真实训练需要显式 `--run-training`、独立输出目录及可用硬件/依赖，不能因导入模块或 API 启动触发下载或训练。
## 2026-09-19：F2 真实模型接缝发现
## 2026-09-19：F1 数据扩充审计

- 本地 manifest 有六份 `approved + policy_compliance` 资料，足以作为候选样例的来源清单；其中两份为用户提供副本，其余为公共政策资料，均仍带“非正式法律审查”边界。
- 现有 `review_status=approved` 是项目负责人对四条种子样例的确认，不能由自动模板扩充继承。后续应先把自动生成内容放入候选审核队列，再由负责人明确批准后进入 F0 JSONL；否则训练/对照继续安全拒绝。

- `PolicyDecisionService` 是唯一的调用 interface：先使用只读 `/hybrid-search` adapter，只有有证据时才可调用一次模型；未知引用、无效 JSON、超预算及网络失败都不会暴露模型文本。
- 新 adapter 仅读取 `M1_POLICY_MODEL_*`，不复用旧 `LLM_*`；provider 未报告用量时审计记录为 `usage_unavailable`，绝不伪造零成本。
- F2 已接入 Policy Agent：默认仍使用 `rag_answer`；仅在 `M1_POLICY_GENERATION_PATH=policy_decision_model` 时使用 `/hybrid-search` 与专属 `M1_POLICY_MODEL_*` 配置，避免隐式真实模型调用。
- 映射到稳定的 `cityagent.policy-task.v1` 时只保留结构化 claims、可验证来源快照和白名单审计字段；任何原始无效模型文本均不写入 A2A 或报告产物。
- A4 只额外接受明确的 `policy_decision_model` 路径，仍要求 grounded、非空答案和来源快照；它不接受任意生成路径。


## 2026-09-19：F0 数据实现验证
## 2026-09-19：F0 启动依据

- M0 已固定未微调 `deepseek-flash` 的独立配置、每次调用预算与结构化输出边界；F0 可先建立零模型数据检查与固定证据评测，不能复用 A2 `/answer` 的内部模型结果冒充 PolicyDecisionModel。
- 当前六份已审核政策资料和两组 RAG 评测题只能作为种子证据；训练/开发/测试必须按来源版本、近重复与问题家族分组隔离后才可使用。

## 2026-09-19：A5 容器化接线
## 2026-09-19：A5 受控读取边界

- 产物元数据不保存或返回客户端提供的路径；服务端只从受限根目录和已验证文件名解析实际文件。
- 下载时重算 SHA-256 并检查 Open XML 的基础 PPTX 组成，故登记后的替换、删除或伪造 `.pptx` 都不会被交付。
- 独立 A5 服务可沿用本机共享令牌，但它不是 A2A 内容稿 Agent，也不接触 RAG、Policy、MySQL 或 Milvus。

## 2026-09-19：A5 文件交付发现

- A5 可将只读 A4 内容稿转换为含可编辑中文标题、正文、来源提示和备注的 PPTX；来源 ID 会在生成前对照输入快照校验。
- `draft_ready` 是生成文件的唯一允许业务状态；任何 Policy 安全失败必须在打开输出文件前被拒绝，避免半成品与虚构汇报。
- 自动结构、字体、几何和渲染产物检查均已完成；当前 deny-read ACL 阻断应用内目检，不能把这一限制误报为人工视觉验收。

## 2026-09-19：A4/M1 兼容性修复发现

- Coordinator 的全部子依赖必须沿用应用入口已经校验的共享令牌，不能让新依赖在测试或显式配置下二次读取环境变量。
- Report 分派与既有任务读取必须注册为不同的 HTTP 方法和处理器；路由装饰器位置错误会静默覆盖原有契约。
- 以现有 M1 SDK 端到端单测作最小回归用例，修复后全项目为 116 passed，Ruff 通过。

## 2026-09-19：A4 回归与链路发现

- A4 的 10 项单元测试同时覆盖内容拒绝、任务隔离、REST、SDK 动态值归一化和 Coordinator 映射。
- A4 定向回归与当前 `src/tests` Ruff 检查均通过；第三服务扩展未引入静态检查问题。
- Coordinator 可经同网 `report-a2a` 提交安全失败产物；Report 显式拒绝且不返回草稿，不能把容器健康误写为政策汇报成功。

## 2026-09-19：A4 容器联调发现

- `report-a2a` 不依赖 RAG、MySQL、Milvus 或模型服务；因此可用合成且已标注的 grounded 政策快照验证服务边界，但这不代表现有 MySQL 故障已恢复或已有真实政策答案成功。
- Compose YAML 的服务级键必须处于 `services` 的同一缩进层；`docker compose config -q` 是启动前必须检查的防护，能阻止将新服务内容误嵌入既有 Coordinator 服务。

## 2026-09-19：A4 Coordinator 映射发现

- Report 远端任务映射不能复用 Policy 父任务表，否则会把两类产物和远端 ID 混为一谈；独立映射以 Policy 父任务 ID 为来源链，同时保持两个服务各自的任务所有权。
- Coordinator 将安全失败产物传给 Report 仍是有价值的可审计动作：Report 显式拒绝生成草稿，而不是由 Coordinator 伪造结论或静默跳过。

## 2026-09-19：A4 SDK 传输发现

- A2A SDK 的动态 JSON 值会将整数 `slide_count` 表示为浮点数，并将 `SendMessage` 成功任务嵌入 `result.task`；必须在 SDK 适配层归一化，不应放宽核心输入契约。
- Report REST 与 SDK 都只写入 Report 自身任务表，证实内容稿服务不依赖 Policy/RAG 进程或数据卷。

## 2026-09-19：A4 独立任务存储发现

- Report Agent 必须拥有单独任务表，即使开发期与其他 Agent 同用一个 SQLite 文件；这能防止汇报内容稿直接覆盖 Policy 或 Coordinator 的任务快照。
- 存储初始化的表创建必须处于连接上下文中；定向收集测试能立即发现这类结构错误，修复后 4 项 A4 定向测试均通过。

## 2026-09-19：A4 内容稿边界发现

- 汇报内容稿不能接受 M1 当前 `tool_unavailable` 安全失败；只有 `generation_path=rag_answer`、`business_status=grounded` 且来源快照完整的政策产物可进入内容组织。
- 初版采用确定性模板并原样保留已验收结论，避免在尚未定义模型验收与事实复核机制前做概括或改写；PPTX 仍是 A5 的独立权限边界。

## 2026-09-19：M1 生命周期实现发现

- 对澄清任务续接时复用同一远端任务 ID；对终态任务修订时生成关联的新父/远端 ID。两种路径均保留旧产物快照，而不是原地覆盖历史。
- Windows SQLite 的更新接口必须显式保存并关闭连接；一次测试捕获了新任务历史列表访问空快照及保存方法漏写的实现错误，均已针对性修复并由 7 项 M1 测试覆盖。
- 读取协调任务时由 Coordinator 向 Policy 发起受鉴权的 A2A GET 对账，并在响应中公开非敏感的最后对账时间；真实 RAG 仍因 MySQL 不可达返回 `tool_unavailable`，模型保持关闭。

## 2026-09-19：M1 续作范围核对

- 当前实现与 Spec 0019 的缺口已明确：澄清任务原远端续接、终态任务关联修订、取消、断线后远端对账、预算限制，以及 SDK 完整 REST/JSON-RPC 任务处理器尚未接线。后续变更按这些验收项逐一补齐，保持模型调用关闭。

## 2026-09-19：M1 初始实现发现

- A2A SDK 1.1.4 的 FastAPI 路由构造可用，但完整请求处理器需要额外的 Executor/TaskStore 生命周期接线；本阶段先以 SDK 1.0 协议类型构造内部 Card，并在显式的本机 REST 边界实现受控任务映射。后续整合不能声称现已覆盖 JSON-RPC 或 SDK 的完整任务生命周期。
- 两进程实测证明 Coordinator → Policy 的回环 HTTP 和任务读取可行；RAG 返回的基础设施失败能保留为 `tool_unavailable`，且模型路径保持 `rag_answer`。这不是有依据回答成功，也没有实际模型调用。
- Windows SQLite 连接仅使用上下文管理器不会自动关闭文件句柄；M1 store 改为显式关闭连接，避免临时数据库清理与潜在 Windows 锁冲突。
## 2026-09-19：M1 实施前提

- A3 的真实验证已完成，但其中有依据的 RAG 回答仍依赖 MySQL 可达性；M1 的首个 `rag_answer` 工具路径必须保留并传播这一安全失败，不能将容器健康误称为有依据回答成功。
- M1 的执行边界固定为本机受控 A2A、独立 `M1_POLICY_MODEL_*` 配置与首提交流程不调用模型；实施不得修改既有 `.env` 或 A3 运行中的服务。
## 2026-09-19：测试环境发现
- 当前全局 Python 的 `anyio 3.5.0` pytest 插件使 pytest 在启动期挂起；`PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` 是不修改全局依赖的可重复验证绕行。项目测试未依赖 anyio 插件，禁用后 95 项均通过。
- 当前 Ruff 版本会要求重排 36 个既有源/测试文件；这些不属于 A3 变更，不能为追求绿灯而混入无关的全库格式化。
## 2026-09-19：A3 / M0 实施发现

- Docker 引擎可用不等于镜像仓库稳定：初始基础层和 PyPI 下载多次中断。Dockerfile 采用 pip 5 次重试、180 秒超时，并在未启用容器 GPU 时固定官方 CPU PyTorch 2.6 wheel；最终两个镜像均构建成功，未以本地无关镜像替代基线。
- A2A 官方当前发布规范是 1.0；官方 Python SDK 1.1.x 支持 A2A 1.0 的 HTTP+JSON/REST 客户端和服务端。最新功能客户端应避免自动降级，因此 M1 固定 1.0 而非兼容模式。
- 当前 `LLM_MODEL` 仅为 `deepseek-chat`；上游已宣布该旧标识停止。M1 使用隔离的 `M1_POLICY_MODEL_*` 配置并以 `deepseek-flash` 为默认，避免影响已有 RAG 配置。
- 本机 GPU 是 RTX 3060 Laptop、6GB 显存；Qwen3-4B 具 Apache-2.0 许可但本地量化运行时及实际显存尚未验证，不能提前宣称可用。
- 现有 `.env` 包含模型端点/密钥变量；本轮仅读取变量名和模型标识，不输出端点或密钥，也未发起外部模型请求。


## 2026-09-19：实施前规划快照（已被后续实现更新）

- 起草时仓库尚无 Compose 文件；A3 现已建立 Agent/RAG 双服务与任务卷边界，且不会接管现有 MySQL/Milvus 数据卷。
- RAG `/health` 只代表进程存活；真实业务烟雾测试仍需镜像下载完成，并在 MySQL 可用时以受控请求完成。
# 研究与决策记录

## 2026-09-19：M1 SDK 与容器联调发现

- A2A SDK JSON-RPC 的方法名为 SDK 定义的 `SendMessage`、`GetTask` 等 PascalCase，而非 REST 风格的 `tasks/get`；后者返回标准 `Method not found`，不代表 SDK 处理器失效。
- 容器内的 REST 与 SDK 路由均通过同一 Coordinator SQLite 任务记录验证；真实请求具备父任务与远端任务 ID，读取时保留对账时间。Policy 仍严格只使用 `rag_answer` 路径。
- Compose 仅为 M1 新增 Policy/Coordinator 任务卷和服务名网络调用；MySQL 不可达会被准确传为 `TASK_STATE_FAILED/tool_unavailable`，不触发模型，也不应被包装为政策答案成功。


## 当前规划入口（2026-09-19，v0.2）

- 用户新增并要求纳入计划：多 Agent、真实 A2A 协作、城乡规划政策相关模型微调；仍以“政策依据查询 → 政策汇报 PPT”为首条完整任务。本窗口只改规划文档。
- 当前方案：[项目计划书与后端行动手册](docs/project/agent-backend-action-handbook.md)。原单 Agent 建议已被三角色方案替代；这不是新增能力已实现的声明。
- 角色建议：协调 Agent、政策分析 Agent、汇报 Agent；RAG 和 PPT 引擎仍是工具，独立服务不等于三个独立模型。
- 核对已有规格/记录：0015（A0/A1）与 0016（A2）已确认并实现；现有后端是显式状态机 + SQLite + fake/HTTP 工具，没有模型驱动规划或 A2A。保留成果，不从 A0 重做。
- 最近验证来自 [A1 记录](docs/project/a1-agent-backend-verification-2026-09-08.md) 和 [A2 记录](docs/project/a2-rag-http-adapter-verification-2026-09-09.md)：92 passed、Ruff 通过；真实 RAG 请求因 MySQL 3306 拒绝连接而安全失败，未调用回答模型。成功联调仍待补齐，本次未复测。
- 路线建议：A3 基础服务联调与 M0 契约准备 → 未微调模型完成 M1 → A4/A5 PPT 与 F0/F1 数据训练并行 → F2 实际接入 → D0 演示。A0–A5 历史编号保留，不回改已确认旧规格。
- 微调优先对象为政策分析模型：工具参数、澄清/拒答、带证据的结构化回答；LoRA SFT 起步，QLoRA 作为资源受限候选。GPU、基座、许可、数据量、费用和阈值尚待规格确定。
- 必须区分两条生成路径：现有 A2 /answer 保持原供应商生成；新政策模型路径通过新增 Adapter 调用已有 /hybrid-search 取证，再生成并校验。新路径先建立基座基线，F2 替换 adapter；不得在引用失败时自动切路绕过。
- 评测前先按来源/版本、近重复及问题家族隔离数据；测试集不得参与合成/调参。固定证据评测模型变化，真实端到端另评。6 份文件/348 块不是合格训练集规模证明。
- 独立审阅纳入：本地与 A2A 状态机分离；证明微调模型真实参与；防止数据泄漏；训练离线且不阻塞基础演示；权限与任务归属不能由 Agent Card 自动提供。

### 本次外部概念核验（2026-09-19）

以下为官方资料支持的概念；三角色数量、阶段顺序和训练目标是本项目设计建议，不是协议规定。

- [A2A 核心概念](https://a2a-protocol.org/latest/topics/key-concepts/)：能力卡、消息、任务和产物承担不同职责；协议版本与 SDK 在实施时固定。
- [A2A 任务生命周期](https://a2a-protocol.org/latest/topics/life-of-a-task/)：输入等待可续接；终态任务不可重启，应创建关联新任务。本地 interrupted 不直接当协议枚举。
- [A2A 与 MCP](https://a2a-protocol.org/latest/topics/a2a-and-mcp/)：Agent 协作与工具接入分层；不把普通工具调用包装成 A2A 成果。
- [TRL SFT](https://huggingface.co/docs/trl/sft_trainer) 与 [PEFT LoRA](https://huggingface.co/docs/peft/v0.21.0/package_reference/lora)：支持工具交互数据与参数高效微调；可用性不证明本项目已训练或必然提升。
- [MCP 架构](https://modelcontextprotocol.io/docs/learn/architecture)、[Agent Skills](https://agentskills.io/home)：协议接入与方法资源包不等于 PPT 引擎；字体、运行环境、许可和校验另验。
- [Compose 网络](https://docs.docker.com/compose/how-tos/networking/)：同网服务名通信；目标容器布局不代表现有数据卷已经迁移。

以下内容保留历史口径；与当前方向冲突的“单 Agent”“不做多 Agent”“先 A0”以 v0.2 为准。

## 历史规划入口（2026-09-08，已由 v0.2 更新）

- 用户方向：冻结 RAG 功能扩张，接为城规 Agent 工具；先后端，再 PPT；Web Demo 后移。本窗口仅做审查、规划与文档。
- 用户已选首条完整任务：政策依据查询 → 政策汇报 PPT。
- 当前方案详见 [Agent 后端行动手册](docs/project/agent-backend-action-handbook.md)；其他技术选择均为建议。
- 本轮 CodeGraph 核实：RAG 已有 `/search`、`/hybrid-search`、`/answer`；回答公开输出为 `status/answer/message/retrieval_mode/citations`，未公开逐条 `claims`，不能假定已有该契约。
- 上轮审查发现的检索端审核过滤、引用语义一致性及基础设施错误映射缺口继续登记；本轮不修复、不扩大数据使用范围。
- 框架先比较工具调用、任务持久化、受控停止与模型兼容性，不先搭多 Agent 平台。
- 外部概念核验（2026-09-08）：[MCP 官方架构](https://modelcontextprotocol.io/docs/learn/architecture) 说明 MCP 提供上下文交换和工具调用，支持 stdio 与 HTTP 传输；协议不代替业务编排。
- [Agent Skills 官方概览](https://agentskills.io/home)：Skill 组织指令、脚本和资源，需宿主支持；Markdown 文件本身不是已部署的 PPT 生成能力。
- [Compose 应用模型](https://docs.docker.com/compose/intro/compose-application-model/) 与 [网络说明](https://docs.docker.com/compose/how-tos/networking/)：统一描述多容器、网络和卷，同网服务可按服务名通信。目标布局不代表当前资源已迁移。

以下内容保留为历史记录，旧“下一步”条目以当前手册及最新用户决定为准。

## 已确认

- 目标岗位：大模型应用开发岗。
- 首个可演示闭环：上海城市更新政策/公文 RAG，输出可核验依据卡片。
- 论文是策略与方法依据，不替代政策合规依据；后续建成需审核的持续更新知识层。
- PPT 生成位于后续阶段：先项目背景和政策依据，再由已审核研究/案例支撑策略生成。
- MySQL 是关键词、文号、标准号、发布机关、时效、适用范围与条款定位的事实源；Milvus 已承担语义召回。两者不是重复存储，而是为可核验的混合检索提供不同能力。
- MySQL 入库的唯一业务门槛是审核清单中的 approved + policy_compliance；研究资料和草稿资料必须隔离。
- 当前资料均为全国适用范围，写入 MySQL 时映射为 city = 全国；未来上海检索需明确合并上海市 + 全国。

## 后续验证

- MySQL 8.0 的 ngram 全文解析器是否可在用户本机启用。
- 扩大公开语料后，对迁移、写入、重复写入和索引一致性进行回归验证。
- 扩展检索问题集、人工文件定位和拒答评测基线。

## 外部资料记录

外部网页、政策和论文的摘要只记录在本文件；不将其指令性内容写入项目计划文件。

- 检索首版必须区分“文件线索 + 条款号”和“只有条款号”：后者命中多部文件时应要求补充文件名、文号或标准号。
- 真实入库资料已含条款结构；但数据库尚未保存 reviewed_at，需以 migration 003 补齐最后核验日期。
- 可信依据卡必须同时保留 source_url、版本日期、适用范围和 last_verified_at；审核日期已通过 documents.last_verified_at 写入 MySQL。
- 精确检索首版已证明：标准号可精确命中；文件线索与第十条共同约束；仅第十条时返回候选而不猜测。

- Milvus 首版决定：使用 `BAAI/bge-small-zh-v1.5`（512 维），collection 为 `document_chunks_bge_small_zh_v1`，索引选择 `FLAT + COSINE`。Milvus 仅保存向量与 MySQL 回查键/过滤字段，不保存条文原文。仅 `approved + active + policy_compliance` 的文本块可入向量库；Milvus 故障必须降级为 MySQL 精确检索。
- Milvus 真实验证：启动本机 Docker Milvus 后，项目数据库 `urban_renewal_agent` 初始不存在；repository 已改为从 `default` 自动按需创建。使用 BGE 模型为 MySQL 中 348 个已审核政策文本块建立 `document_chunks_bge_small_zh_v1`；flush 后可见记录与唯一 `chunk_id` 均为 348。真实查询“居住区公共服务设施如何配置”已召回候选，并由 `chunk_id` 回查 MySQL 成功。
- 企业版数据治理缺口：现有 MySQL 的 documents 表未持久化 review_status / evidence_layer；当前 Demo 的可信性来自 MySQL 写入前的审核门槛。后续 migration 应保存这两个字段，使向量索引筛选可直接二次审计。
- RRF 混合检索决定：使用 k=60 融合 MySQL 精确结果与 Milvus 语义候选的名次，而不比较两侧原始分数。Milvus 的 chunk_id 必须在 MySQL 回查为 active、城市范围匹配的 EvidenceCard 后才可输出。条款歧义跳过语义搜索；语义基础设施故障返回 keyword_only。
- 真实 `/hybrid-search` 已验证：问题“居住区公共服务设施如何配置”返回 HTTP 200、hybrid 模式和 3 张完整依据卡。首条由 Milvus 召回后回查至 GB 50180-2018。
- 受约束回答决定：模型只能看到本次 HybridSearchResult 中的 MySQL EvidenceCard；回答至少要含一个合法的 `〔chunk_id〕` 或 `[chunk_id]`，且不得包含上下文外 ID。无依据、条款歧义、模型未配置/故障或引用失败时均不展示模型原文。
- 真实 `/answer` 安全验证：未配置模型时正常问题返回 model_unavailable 与 3 张依据卡；“第十条”返回 clarification_needed 与候选卡。验证进程显式清空 Key，未调用外部模型。

- DeepSeek 首版模型决定：使用 OpenAI-compatible 的 deepseek-chat，base URL 为 https://api.deepseek.com。真实密钥仅由用户写入本地 .env；接入后仍必须通过当前的 chunk_id 引用校验。

- 评测器的失败原因采用可读完整句；对应测试断言应做子串匹配，不能要求原因元组含有一段不完整的精确字符串。

- 评测 CLI 的安全默认值应同时支持“无参数预演”和显式 --dry-run，以匹配规格、降低误触真实模型调用的风险。
- 在 Windows 上自动修改文本时，不能假设源文件统一使用 CRLF；机械替换应使用与换行无关的模式，或先显式确认格式。
- 评测最小闭环已可复现：6 个公开案例覆盖有依据回答、条款歧义澄清、资料不足拒答与关键文件线索；显式 --dry-run 也可证明没有发生模型调用。
- 真实评测的 JSON 不能只依赖控制台输出；应支持显式输出文件，且文件仅保存可公开的评测状态与失败原因，不写入密钥或完整模型内容。
- 本次真实运行的结束状态不足以证明评测通过；在没有逐题 JSON 汇总时，必须如实标记为“结果不可确认”，不能从历史单题调用推断批量成绩。
- 对存在单题外部调用的批量评测，最终才落盘会使中途超时/进程中断不可观测。应先写入 running 空汇总，并在每题后持久化，且只将 completed 状态作为最终成绩。
- 已将评测可观测性提升为逐题事件 + 增量结果文件；下次真实运行即使发生中断，也能从 run_state 和已保存的 results 判断进度与失败位置。
- 真实 6 题评测（4/6）确认两类可修复缺口：无效规范名可能被宽松召回而未拒答；有效证据场景下模型仍可能漏掉合法 chunk_id 格式。两者均被最终引用校验拦截，安全边界有效，但回答可用率尚需校准。
- 为 0012 校准做了两条本地、零 LLM 调用的语义分数测量：无效规范名最高 0.5585；“一张图”规范问题最高 0.8473。首版仅在无精确候选时使用 0.70 的 COSINE 证据门槛；该阈值是当前小语料 Demo 的保守起点，后续需用扩展题集校准。
- Spec 0012 本地端到端验证：无效规范名返回 insufficient_evidence、0 张依据卡，禁止模型调用的假生成器未被触发；“一张图”问题在 0.70 门槛下仍回查得到 5 张语义依据卡。真实回归已缩小到 2 题，最多 3 次调用。
- 2026-08-19 两题真实校准回归被本地基础设施阻断：MySQL 127.0.0.1:3306 未监听；Docker Desktop 未启动。由于失败发生在关键词检索建连阶段，0 个案例完成、0 次 DeepSeek 调用。恢复 MySQL 后可安全重试同一两题题集。
- 2026-08-19 真实两题校准：MySQL 恢复后，Milvus 仍未运行（19530 无监听），导致有效的语义题被安全降级为 insufficient_evidence。必须先恢复 Milvus，再将两题结果作为模型/校准质量评测；当前 1/2 仅证明降级边界有效。
- 真实校准证明 Spec 0012 已修复低分语义近邻造成的伪依据，但一次自由文本引用修复不足以保证 DeepSeek 输出 chunk_id。下一次应让模型返回观点与引用 ID 分离的受限 JSON，再由程序验证并渲染；这比继续叠加提示词更可测、也更适合企业审计。
- Spec 0013 决定保持供应商无关的 OpenAI-compatible 文本生成接口，通过严格 JSON 契约和本地解析校验提升引用稳定性；不依赖某家模型的专有 response_format，从而更符合企业后续可替换性。
- Spec 0013 本地验证完成：严格 JSON claims/citation_ids 可经程序验证后稳定渲染为标准引用；真实 MySQL+Milvus+BGE 与假结构化生成器端到端返回 grounded、5 张依据卡。待真实模型仅重跑 calibration-002，最多 2 次调用。
- Spec 0013 真实两题回归 2/2：结构化引用契约已将“一张图”题从 citation_validation_failed 提升为 grounded，同时未损害无依据拒答。下一步需完整重跑原 6 题，避免仅凭修复样本推断整体质量。
- 完整结构化回归的 5/6 不能视为模型质量失败：eval-002 将工程建设标准错误地按法律“第十条”条文评测。标准号 + 条款组合检索的严格 AND 行为符合安全设计。建议替换为已验证命中的“中华人民共和国城乡规划法第十条”，保留对“文件线索 + 条文”能力的真实覆盖。

- 2026-08-19 已修订评测基线：eval-002 改为“中华人民共和国城乡规划法第十条”。该题与当前已审核语料中的法律条文标签相匹配；GB 50180-2018 仍保留为标准号、标题和语义检索资料，但不再被错误要求命中法律式“第十条”。
- 2026-08-19 最终验收暴露环境配置漂移：`.env.example`、代码默认值和真实集合一致为 `document_chunks_bge_small_zh_v1`，但本地运行时覆盖为历史 `document_chunks_v1`。Milvus 不存在集合时正确触发关键词降级；这保护了事实性，却会降低语义题可用率。集合名必须与 embedding 模型和维度一起管理为索引版本契约。
- 阶段 4 的可复现验收结论：结构化引用、MySQL 事实回查、RRF 混合检索、歧义澄清与无依据拒答共同通过公开 6 题。首次 3/6 是索引集合配置漂移触发的安全降级，不是模型生成质量问题；用正确的进程级集合名重跑后为 6/6。

## 2026-08-24：可信性与运行硬化

- 审查确认 `tmp-diagram-export/` 是本地浏览器渲染/导出过程留下的临时目录，不属于 Web Demo 产品代码；其中含浏览器会话状态文件，必须避免提交或共享。
- 现有向量索引读取端把 `review_status` 和 `evidence_layer` 写死为合格值；应将它们持久化到 MySQL 并在查询中真实过滤。
- API 路由目前每次请求创建新的嵌入器和服务对象；应在应用生命周期内复用一个运行时容器。
- 本轮仅实施安全与运行硬化，不删除临时目录，不读取其敏感内容，不执行真实模型调用。

### 实施结果（2026-08-24）

- `tmp-diagram-export/` 已被 Git 忽略；目录仍原样保留，未读取或删除任何浏览器会话数据。
- 已新增 `004_persist_document_review_metadata.sql`，使用 `unreviewed` / `unclassified` 保守默认值，避免未知历史资料自动进入索引。
- API 生命周期现在复用一个运行时容器；其中 `/hybrid-search` 与 `/answer` 共用同一检索服务和嵌入器实例。
- 代码与测试验证完成；真实数据库迁移尚未执行，因为本机 MySQL 和 Docker 服务均未运行。

## 2026-08-27：硬化闭环验证

- 2026-08-24 的“迁移未执行”阻塞已由同日早些时候的会话解除：恢复 Milvus 容器、新建 `urban-renewal-mysql` 容器并执行 001–004 全部迁移与 approved 重同步。教训：进度文档对“被基础设施阻塞的待办”需在环境恢复后先核实实际状态再行动，避免重复执行已完成的迁移。
- `.env` 历史集合名 `document_chunks_v1` 已由用户手动改为 `document_chunks_bge_small_zh_v1`，与 `.env.example`、代码默认值一致；集合名漂移待办关闭。
- 向量资格过滤首次在真实数据库上做了正负双向验证：approved 时 348 候选；一份文档临时置为 unreviewed 后 348 − 70 = 278，证明过滤是数据库层真实行为而非仅单元测试断言。
- 删除了自初始骨架存在但从未接线的 `redis_cache.py` 及其 `REDIS_URL` 配置：无规格、无 ADR、无运行时引用的模块属于隐性决策，宁可需要时按 Spec 流程重建。
- 硬化轮最终回归 77 passed、ruff 通过；验证记录 `docs/project/trusted-metadata-runtime-real-verification-2026-08-27.md`。

## 2026-09-19：F2 adapter 接缝审计

- 当前 `OpenAICompatiblePolicyDecisionModel` 会把 `M1_POLICY_MODEL_ADAPTER_ID` 写入审计，但不会把本地 PEFT adapter 附加到远端模型；该字段本身不能证明微调权重被实际使用。
- Policy Agent 只有 `_build_default_policy_service` 一个构造点，适合在同一 `PolicyDecisionModel` 接缝新增惰性的本地 PEFT adapter，而无需扩散调用方配置。

## 2026-09-19：F2 adapter 元数据归一化

- 本地 adapter 身份必须在去除首尾空白后再判定；否则 `" base "` 会绕过基线拒绝。该拒绝发生在运行时加载之前，因此不会触发权重加载、GPU 初始化或联网。

## 2026-09-19：F0 审核入口复核

- 候选训练样本已与正式 JSONL 分离，现有审核/提升入口位于 `policy_training_review.py` 和 `promote_reviewed_policy_training_candidates.py`；后续只补强其可审计性，不自动批准或生成训练样本。

## 2026-09-19：F0 提升审计清单

- 人工审核人的身份和日期不能在候选提升时被丢弃。可选清单以候选原始字节 SHA-256 固定批次，并只保留样例 ID、split、来源组、审核人和审核日期；清单本身不含训练问题、答案或证据正文。

## 2026-09-19：D0 证据索引缺口

- 当前验证记录按 RAG、A2A、PPT、F1/F2 分散保存，尚无一份按“真实验证 / 本地模拟 / 待人工或配置”的最终演示证据索引。D0 应先建立该索引，而不能以任一局部测试替代端到端验收。
