## 2026-09-19：F2 模型路径设计启动

- 已新增纯证据检索、单次模型调用、严格 JSON 决策及独立 adapter 的实现；定向 fake 回归覆盖回答、引用失败、检索安全状态、预算和专属模型配置。
- 工具记录：首次多段状态映射补丁因 hunk 锚点不准确而在写入前拒绝；测试标注先误用 Python 3.11 的 `typing.Self`，后改为项目已有的 `typing_extensions.Self`，无模型调用。

- F2 接线时一次零上下文插入定位错误，导致服务与安全审计函数短暂不完整；在运行或部署前由 compileall 与定向测试发现并按精确行号修复。首次定向回归为 `17 passed, 1 failed`，失败原因是 `_safe_model_audit` 缺少 return，现已补回，未调用真实模型。

- 本轮恢复时普通受限读取仍受 Windows deny-read ACL 阻断，授权只读入口可用；两次 `git apply` 记录补丁分别因锚点/计数不匹配在写入前中止，未改动代码。
- F2 接线完成本地验证：新增策略 Agent 集成回归，覆盖已验收 A4 产物、无效模型输出隔离和恢复任务的一次模型预算；定向 `18 passed`，完整 `138 passed`，Ruff 通过，Compose `--no-interpolate` 配置通过。未调用真实模型、网络、数据库或容器。
- Compose 首次终验发现 `M1_POLICY_MODEL_ADAPTER_ID` 被补丁置于 `ports` 段，YAML 解析在写入前的配置检查中发现；已移至环境变量段并复验通过。

## 2026-09-19：F1 零训练实验入口

- 新增 LoRA 实验规格、F0→action-SFT 转换器和默认 `prepare_lora_experiment.py` 清单命令；记录数据/内容哈希、split 统计、LoRA 超参和训练库加载状态。预演不导入模型/GPU/训练库。
- 验证：F1 定向 `3 passed`；默认命令确认当前种子为 train/development/test = 2/1/1、`training_ready=false`，在触及训练依赖前拒绝真实训练。一次工具调用文本转义错误在执行前由工具解析拒绝，未运行命令或改变文件。
- F1 加入后的全量验证：`141 passed`、`ruff check src tests scripts` 通过、Compose `--no-interpolate` 通过、`git diff --check` 无补丁空白错误。首次全量 Ruff 仅报测试导入排序，自动排序后全项通过；未加载模型、GPU、训练库或外部服务。

- 新增 `docs/project/f1-f2-local-verification-2026-09-19.md`：区分本地安全骨架与尚未发生的真实基线/训练/adapter 调用，列出数据、专属模型与 A5 人工预览的后续条件；不修改外部服务或密钥。

- 只读盘点确认本地有六份已批准政策合规资料；未自动扩充或把模板样例标为 approved。真实 F1 仍需要人工审核的候选数据，真实 F2/A5 仍需要用户提供的标准本地令牌/模型配置，未尝试读取既有容器凭据。

## 2026-09-19：Docker 只读状态核验

- Docker 守护进程及 rag-api、policy-a2a、coordinator-a2a、report-a2a 均为 healthy；四个公开 `/health` 实际返回 `status=ok, version=0.1.0`。未发送 A2A 任务、未调用模型、未读取 token 或容器环境变量。
- `docker compose ps` 首次因当前宿主进程没有 `MYSQL_HOST` 插值变量而在读取 Compose 文件前拒绝；改用 `docker ps` 和公开 health endpoint 完成同等只读运行状态核验。该错误不表示已运行容器不健康。
## 2026-09-19：F1 候选审核提升流程

- 新增候选样例 schema、显式审核提升 CLI 与候选目录说明；提升只接受 `decision=approved` 且含审核人/日期的候选，目标文件预存时拒绝覆盖，输出后复跑 F0 validator。
- 定向验证 `2 passed`、Ruff 通过；未读取网络、数据库、模型、GPU 或容器凭据，也没有自动生成或标注任何 approved 训练样例。
- 候选审核流程加入后最终本地验证：完整 `143 passed`、Ruff 通过、Compose `--no-interpolate` 通过、`git diff --check` 无空白错误；Git 仅报告既有文本的 LF→CRLF 归一化提示。



- 更新 task_plan 下一步时，含上下文的首个补丁因既有行尾/锚点差异在写入前失败；改为精确删除旧三行后插入新清单，成功且未影响代码或运行时。

## 2026-09-19：低频续办自动化

- 已创建每五小时一次、附着当前对话的低频续办自动化：状态无变化时保持安静，仅在完成、失败、重要变化或确需本机配置/人工审核时提示；明确禁止读取凭据或擅自启动真实模型、训练和外部写入。首次创建缺少当前对话目标而被服务拒绝，改为 `destination=thread` 后创建成功。
## 2026-09-19：真实链路无密钥预检

- 新增 `check_real_chain_readiness.py`：只报告共享令牌和专属模型配置是否存在、F1 数据是否达标，绝不保留、打印或读取具体凭据，且不连接服务。当前宿主进程预检为 token/model 均未配置、training_ready=false。
- 定向 `2 passed`；首次 Ruff 仅报新测试导入排序，自动整理后完整 `145 passed`、Ruff 与 Compose `--no-interpolate` 通过、`git diff --check` 无空白错误。
- 数据卡与 F1/F2 验证记录已补充无密钥预检用法和最新 `145 passed` 结果。首次合并文档补丁因多段 hunk 计数不匹配在写入前失败；随后拆分为单文件补丁。一次补丁入口参数误写为 `git apply`（Git 子命令不存在）而中止，改回 `apply` 后成功；未影响代码、凭据或服务。

## 2026-09-19：F0 零模型实现收尾

- 新增 F0 数据契约、JSONL validator、数据卡与零模型验证命令；训练/开发/测试来源组隔离、审核、引用、隐藏推理与来源哈希均由回归覆盖。
- 验证：F0 定向 `5 passed`；完整项目 `127 passed`；`ruff check src tests scripts` 通过；零模型命令输出 4 条样例、三类 split 与四类动作统计，未调用模型、网络、数据库或训练。
- 工具记录：首次模块误放在仓库根目录导致导入失败，已移动到 Python 包；首次样例含无效 SHA-256、跨 split 测试未共享来源组，均由 validator 测出并修正；一次合并补丁因 hunk 不匹配在写入前中止；既有文件的 `apply_patch` 仍受 ACL 限制，改用最小 `git apply` 补丁。

## 2026-09-19：F0 规格启动

- 新增 Spec 0022，固定训练样例的来源、审核、split、工具/结构化期望结果与禁止隐藏思维链的契约；先做零模型 validator 与固定证据基线，不发起训练或真实模型调用。
- F0 已转为 `in_progress`；下一步实现数据校验器、受审核样例和冻结基线运行记录，随后再决定是否申请真实基座调用。

## 2026-09-19：A5 本地收尾验证

- A5 worker 的 Python 逻辑、登记脚本和只读下载边界已完成；完整项目回归为 `122 passed`，`ruff check src tests scripts` 通过。
- Compose 的服务/卷层级已修正；无需任何凭据的 `docker compose config --no-interpolate -q` 通过。真实启动仍只缺经授权的共享令牌来源，人工逐页目检仍受访问控制限制。

## 2026-09-19：A5 真实启动凭据阻断
- 精确定位确认：`coordinator-a2a` 服务头在第 94 行、worker 在第 95 行而造成属性归属错位；错误卷行位于 Coordinator 的 `ports` 块。修复将只移动 YAML 声明层级，不更改任一服务参数。
## 2026-09-19：A5 worker 接线修复中

- 首次 worker 接线验证在测试收集前失败：补丁把 `prepare_manifest` 插入 `register` 方法声明之后，触发 Python `IndentationError`；Compose 将 worker 头与 Coordinator 头交错、卷声明插入 Coordinator 端口块，触发 YAML 解析错误。
- 两处错误均在启动 Docker 服务前发现，未创建容器、卷或修改任何数据；已定位到精确行，下一步按方法边界与 Compose 服务/卷层级分别修复。首次错误记录补丁的 hunk 行数也在写入前被拒绝，已修正。

## 2026-09-19：A5 受控交付实现

- 新增独立 `PptArtifactService` 与只读 HTTP 边界：只登记 worker 自有目录内的文件，复核 SHA-256 和 PPTX Open XML 包结构；下载仅接受产物 ID、受共享令牌保护且不暴露服务端路径。
- 下载前再次校验内容哈希；产物在登记后被篡改或遗失时返回受控不可用状态，不会传回文件。
- 定向验证：A5 元数据、登记与受控下载共 `5 passed`；本轮新增文件 Ruff 检查通过。

## 2026-09-19：A4 修订关联收尾

- `CoordinatorReportService` 现在在创建修订映射前验证被替代映射存在，且要求其属于同一 Policy 父任务；旧映射仍不可变，新映射通过 `supersedes_mapping_id` 显式关联。
- Coordinator REST 回归覆盖“创建内容稿映射 → POST 修订 → 返回旧映射 ID”的完整本地链路；服务级回归覆盖不存在的修订引用被拒绝。
- 定向验证：`2 passed`；本轮涉及文件 Ruff 检查通过。
- 工具记录：首次记录补丁因 hunk 行数错误在写入前中止，已修正；首次 Ruff 检查发现新增 pytest 导入排序，使用 Ruff 定向自动修复后复验通过。
## 2026-09-19：A4/A5 续作恢复

- 已恢复任务计划与演示文稿交付约束；当前优先级保持为 A4 终态修订关联、A5 独立产物边界与受控读取，随后才进入 F0。
- CodeGraph 未索引新加入的 `multi_agent` A4/A5 模块，定位修订接口时改以当前源码和回归测试为准。
- 工具记录：首次受限终端读取规划文件被 Windows deny-read ACL 阻止；改用已授权读取通道成功恢复；首次记录补丁因 hunk 行数错误在写入前中止，已修正。

## 2026-09-19：A4 修订实现恢复

- 上一轮大范围修订补丁因 hunk 计数不一致在写入前被 Git 拒绝，源码未变化；改为分段、带精确行号的补丁继续。
- 恢复计划时发现 F0 的旧待办与新待办重复，已移除重复行，当前优先顺序保持为 A4 修订关联、A5 worker/受控读取、预览检查。
- 下一步继续为 Report 映射增加关联新任务和重放幂等测试，不修改已完成映射。

## 2026-09-19：A4 终态修订续作

- A4 规格验收仍缺少明确的终态修订关联；现有映射只按 Policy 父任务和偏好去重，不能说明某个新任务替代了哪个已完成内容稿。
- 已确定最小修复：由 Coordinator 映射服务根据原 mapping 创建新 Report 请求，保存 `supersedes_mapping_id`，保持原映射和远端内容稿不变。

## 2026-09-19：A5 安全边界与回归

- A5 两个 JavaScript 工具均通过语法检查；`policy_artifact_not_accepted` 输入在生成前被拒绝，确认没有遗留 PPTX。
- A5 变更后的完整项目回归为 `116 passed in 3.99s`，`ruff check src tests` 通过。
- 已更新阶段计划：A5 自动文件链路已验证，但 A4 修订关联、独立 worker/受控读取与可见性目检仍在进行，阶段不提前标记完成。

## 2026-09-19：A5 预览访问阻塞

- 已成功渲染验证版的 6 张预览图，自动检查覆盖文件结构、可编辑文本、字体、页数和几何边界。
- 应用内图片读取与图形预览内核均受 Windows deny-read ACL 阻断，无法完成本轮肉眼逐页检查；未将自动通过表述为人工目检。
- 临时 QA 预览副本只用于检查，未作为项目交付或对外素材；将继续补充 A5 可重复执行与回归验证。

## 2026-09-19：A5 最终校验与预览

- Noto Sans SC 候选已经 finalizer 通过：6 页、16:9、PPTX 包完整、布局检查、字体策略与 Artifact Tool 回读均无警告，并另存为验证版文件。
- 首次逐页渲染在打开文件前因渲染器缺少 `RUNTIME_NODE` 停止；最终文件未被修改。
- 将向渲染器提供同一受控 Node/模块/二进制路径，再渲染所有页面进行目检。

## 2026-09-19：A5 候选 PPTX 检查

- 配齐受控运行时路径后，合成 grounded 夹具已成功生成 6 页候选 PPTX；结构检查显示每页含可编辑标题、正文、来源提示、页码和联调标识备注。
- 候选包的嵌入字体为 Arial，尚不满足中文字体要求，因此不作为最终交付；未进行最终化或对外发布。
- 本机已确认可用的中文字体文件包含 Noto Sans SC、微软雅黑、等线和宋体；下一步锁定明确字体并重新生成、校验和渲染目检。

## 2026-09-19：A5 首次渲染环境错误

- 已建立 Spec 0021、A5 独立渲染脚本和明确标识的合成 grounded 输入夹具；未接触真实政策或数据库。
- 首次 Artifact Tool 渲染在导出前失败：缺少 `RUNTIME_NODE_MODULES`，字体发现无法初始化，未生成 PPTX。
- 将在同一受控 Node 运行时显式提供依赖、二进制和 Python 路径后重试一次；不改用未验证的生成引擎。

## 2026-09-19：A4 回归修复验证

- 原始 M1 SDK 失败用例与 A4 Coordinator API 定向回归均通过（2 passed），`api.py` 已按 Ruff 格式化且静态检查通过。
- 完整项目回归恢复为 `116 passed in 4.22s`；未运行模型、未修改数据库或重建容器。

## 2026-09-19：A4 回归故障修复

- 全量回归首次为 115 passed、1 failed：M1 SDK 应用工厂仅传显式测试令牌时，A4 Report 默认依赖又读取环境令牌而提前失败。
- 以该 M1 SDK 测试作为稳定、最小回归用例；修复为 Report 依赖复用已校验的共享令牌，并恢复被 Report 路由误覆盖的 Coordinator 任务读取路由。
- 修复后的首次格式化捕获未加括号的 lambda 语法错误，且一个假定测试文件不存在；均未运行测试或修改容器，已针对性更正后待复验。

## 2026-09-19：A4 三服务真实安全链路

- 已重建 Coordinator 并以真实 A2A 请求验证 Coordinator → Policy → Report；Coordinator、Policy、Report 均健康。
- Policy 因既有 MySQL 不可达返回 `tool_unavailable`；Report 返回 `policy_artifact_not_accepted` 且不生成草稿，安全边界正确传播。
- Compose 扩展中先后发现服务嵌套、环境变量/依赖项缩进两类 YAML 错误；均已修正，`docker compose config -q` 通过后才启动。
## 2026-09-19：A4 Report Compose 真实验证

- 新增 `report-a2a` 本机回环 Compose 服务和独立 `report_a2a_tasks` 卷；Compose 配置在首次插入时将服务嵌套到 Coordinator，产生重复 `build` 键，已修正结构后通过 `docker compose config -q`。
- 新增受鉴权 `HttpReportAgentClient`，只可向 Report A2A REST 提交版本化内容稿请求；无效远端任务响应会被拦截为类型错误。
- Report 容器已实际构建并健康。真实本机请求以合成、明确标识的 `grounded` 政策快照生成 6 页 `draft_ready` 内容稿，随后读取同一任务成功；未调用 RAG 或模型，也没有生成 PPTX。

## 2026-09-19：A4 Coordinator→Report 独立映射

- 新增 `CoordinatorReportService` 与专属 `a4_coordinator_report_mappings` SQLite 文件；映射保存 Policy 父任务 ID、Report 远端任务 ID、状态与内容稿快照，不覆盖 `m1_parent_tasks`。
- 已验证：相同父任务/听众/页数请求幂等复用映射；Policy `tool_unavailable` 传至 Report 后形成 `policy_artifact_not_accepted`，没有草稿，且原 Policy 产物不变。
- 定向映射测试 2 passed，新增文件 Ruff 通过。下一步：受鉴权 HTTP Report Client、Coordinator API 路由与 Compose 第三个服务。

## 2026-09-19：A4 Report A2A REST 与 SDK 路由

- 新增独立 `report_api` 应用工厂，复用本机 Bearer 与 A2A 1.0 校验，提供提交和读取 REST 路由；不直接访问 RAG、模型或文件系统。
- 新增 `ReportSdkRequestHandler`，SDK JSON-RPC 的 `SendMessage` / `GetTask` 与 REST 共用同一 Report SQLite 任务库。
- SDK 传输会将页数作为浮点 JSON 值、发送结果包在 `result.task` 中；已在 SDK 适配边界归一化并按现有协议测试形状断言。A4 REST/SDK/持久化/内容稿定向测试共 7 passed，相关 Ruff 通过。

## 2026-09-19：A4 Report 任务持久化

- `SqliteJsonStore` 新增独立 `a4_report_tasks` 表；Report Agent 以自身任务 ID 和幂等键保存内容稿，不共享或写入 Policy/Coordinator 任务表。
- 新增 `ReportAgentService`：对已验收输入保存确定性内容稿，对非 grounded 输入保存失败快照且没有正文/文件输出。
- 首次插入 SQLite 表时缩进落在 `get_policy` 内，导致测试收集 `IndentationError`；已移回初始化块并重跑验证。A4 定向测试现为 4 passed，新增文件 Ruff 通过。

## 2026-09-19：A4 汇报内容稿安全骨架

- 新增 Spec 0020，明确汇报 Agent 只接收 `grounded` 的 `rag_answer` 政策产物；本阶段没有模型、PPTX、下载或外部网络权限。
- 新增 `report_contracts.py` 与定向测试：确定性内容稿保留输入来源快照和引用 ID；`tool_unavailable` 等未验收输入严格返回 `policy_artifact_not_accepted`，不产生正文。
- 定向测试 2 passed，新增文件 Ruff 通过。下一步：独立 SQLite 任务持久化、A2A REST/SDK 路由、Coordinator→Report 映射与 Compose 实际链路。

## 2026-09-19：M1 生命周期与真实对账

- 补齐政策 Agent 的澄清续接、不可变产物历史、取消和工具调用预算；补齐协调 Agent 的原远端续接、终态关联修订、取消和读取时远端对账。
- A2A HTTP 端点已接受 `taskId` 以续接父任务，并暴露取消端点；协调任务响应会携带远端 ID、生成路径和最后对账时间。
- 新增 4 项生命周期测试；M1 定向测试 7 passed，完整项目测试 102 passed，`ruff check src tests` 通过。
- 临时双进程复验：父/远端任务 ID 均存在；协调读取实际向政策服务对账并返回时间戳。RAG 的 MySQL 依赖仍不可达，状态保持 `TASK_STATE_FAILED/tool_unavailable`，未调用模型、未把它称为有依据回答。
- 下一步：SDK 完整 REST/JSON-RPC 处理器接线、M1 Compose 服务层，以及后续 A4/A5 与微调阶段。

## 2026-09-19：M1 A2A 最小链路初始实现

- 新增独立 `multi_agent` 包：协调 Agent 保存 SQLite 父/远端/幂等映射；政策 Agent 只经现有 RAG `/answer` 生成 `cityagent.policy-task.v1` 的 `rag_answer` 产物，固定 `claims=[]`。
- A2A SDK 1.1.4 已装入项目隔离环境，并记录为可选 `a2a` 依赖；内部 Agent Card 由 SDK 类型构造，任务端点要求共享 Bearer 与 `A2A-Version: 1.0`。
- 新增定向 3 项测试；完整回归 98 passed，`ruff check src tests` 通过。
- 临时双进程真实联调已成功创建、保存并查询父/远端任务映射；既有 RAG 的 MySQL 仍不可达，结果正确传播为 `TASK_STATE_FAILED/tool_unavailable`，未调用模型。详见 `docs/project/m1-a2a-initial-verification-2026-09-19.md`。
- M1 仍在进行中：待补齐澄清续接、终态修订、取消/对账/预算以及 SDK 完整路由整合。
## 2026-09-19：M1 实施启动

- A3 真实运行时核验已完成：双容器健康、跨服务安全失败映射与重启后任务持久化均有实测记录；不再将其列为 M1 的前置阻塞。
- 用户要求继续，现按已确认的 Spec 0019 开始实现本地受控 A2A 协作；保持 A3 容器、既有数据服务与 `.env` 不变。
## 2026-09-19：A3 Docker 联调状态与 M0 基线

- A3 已新增 Agent/RAG Dockerfile、双服务 Compose、非敏感配置示例、Docker 忽略规则和 3 项静态配置测试；服务边界不包含 MySQL/Milvus，也不复用其数据卷。
- Docker Desktop 已恢复，服务端版本 29.5.3；以进程内环境加载本地密钥并覆盖容器内数据库宿主机地址后，`docker compose config -q` 通过。没有输出密钥，也没有修改 `.env`。
- 初始 Docker Hub/PyPI 下载多次中断：已为 pip 增加 5 次重试与 180 秒超时，并改为官方 CPU PyTorch 2.6 wheel，避免未启用 GPU 的容器下载 CUDA 依赖；两个镜像均构建成功。
- `agent-api` 与 `rag-api` 已真实健康。Agent 通过服务名调用 RAG；MySQL 到 `host.docker.internal:3306` 不可达时，任务安全保存为 `tool_unavailable`，未调用模型。
- 重启 `agent-api` 后，同一任务及其 1 次工具调用仍可读取，证明 `agent_tasks` 卷持久化；详见 `docs/project/a3-container-baseline-verification-2026-09-19.md`。
- M0 已将 A2A 1.0、Python SDK 1.1.x、本机受控鉴权、`deepseek-flash`、单次 4,000/800 token 限额写入规格与决策记录；未安装 SDK、未调用模型。
- 项目内 `.venv` 已安装声明依赖，临时禁用全局环境中会挂起的 pytest anyio 插件后，完整测试为 `95 passed in 4.12s`；全项目 `ruff check src tests` 通过。
- 全库格式检查显示 36 个既有文件会被当前 Ruff 重排，未批量改写；本次新增 `test_a3_container_configuration.py` 已格式化并单文件复验通过。
- pytest 自动加载 anyio 时连 `--version` 都会超过 10 秒；禁用插件或 `-p no:anyio` 均立即退出。该环境问题已隔离在验证命令中，未修改全局 Python 安装。


## 2026-09-19：A3 / M0 规格恢复与起草

- 核对 v0.2 计划、行动手册、既有 A1/A2 记录与 CodeGraph；保留未提交改动，未重新运行测试或服务。
- 确认当前无 Compose 配置；现有 RAG 为单一 FastAPI 入口，Agent 通过 A2 HTTP Adapter 调用它。
- 新增 Spec 0017（A3 基础多容器联调）和 Spec 0018（M0 多 Agent / A2A / 模型契约），均待用户确认。
- 未开发代码、未启动容器、未调用模型、未训练或修改数据库；A2 的 MySQL 连接故障仍是最近真实成功联调的阻塞条件。
# 开发进度

## 2026-09-19：M1 SDK 与 Compose 实际验收完成

- A2A SDK 1.1.4 的 JSON-RPC 处理器已接入 Policy 与 Coordinator；定向 SDK 路由测试验证 `SendMessage` 与 `GetTask` 共用既有 SQLite 任务持久化。
- 新增 `policy-a2a`、`coordinator-a2a` 两个独立 Compose 服务、仅任务 SQLite 卷、回环端口及健康检查；不挂载或接管 MySQL/Milvus/MinIO 数据卷。
- 两个容器均已实际构建、启动并健康。真实本机请求验证 Coordinator→Policy→RAG、父/远端任务映射、读取时对账，以及容器内 SDK `GetTask`；结果仍为 `TASK_STATE_FAILED/tool_unavailable`，原因是 RAG 到 MySQL 不可达，未调用模型。
- SDK/M1/容器定向测试共 4 passed；当前完整项目回归为 106 passed，`ruff check src tests` 通过。M1 以安全失败传播而非“有依据回答成功”完成验收。

## 2026-09-19：项目计划 v0.2，多 Agent / A2A / 微调

- 用户要求将后续提出的多 Agent、A2A 与领域微调要求纳入本次项目计划；本轮仅文档操作。
- 读取现有手册、规划文件、AGENTS 与 A0/A2 规格、A1/A2 验证记录；发现实施窗口已完成 A0–A2，计划保留其状态，不再从 A0 重做。
- 明确当前基线：A1 是确定性状态机而非模型驱动 Agent；A2 模拟验证已完成，但最近真实成功链路被 MySQL 连接故障阻断。92 passed/Ruff 为 2026-09-09 记录，本轮未重新测试。
- 手册升为 v0.2：三角色及拆分理由、A2A 状态与父子任务映射、LoRA/可选 QLoRA、数据隔离与基座对照、实际模型接入、PPT 文件交付和分阶段容器布局。
- 核验 A2A、MCP、Agent Skills、TRL/PEFT 与 Docker 官方资料，并把来源及适用边界记录在 findings.md。
- 独立方案审阅纳入五类约束：状态机分离、微调实际调用、评测防泄漏、离线训练部署、任务/数据权限。
- 保留 A0–A5 编号，新增 M0/M1、F0–F2、D0；更新 task_plan.md、findings.md 与本记录，交接文本改为核对 A0–A2 后进入 A3/M0。
- 保留已有历史、未提交改动和已确认规格。未开发代码、调用回答模型、训练、测试、启动服务或修改容器/数据库。
- 文档验收：四份文件保存内容核对一致，17 个本地文档链接无断链，差异格式检查通过；独立审阅未发现阶段依赖、状态或模型路径的阻断性矛盾。Git 仅提示既有换行策略会将 LF 转为 CRLF。

## 2026-09-08：城规 Agent 后端行动规划

- 用户指定本窗口审查、讨论与保存计划；另一个窗口实现 Agent，并选定“政策依据查询 → 政策汇报 PPT”为首条完整任务。
- 已恢复规划记录并核对工作区改动；规划恢复脚本无补充输出；CodeGraph 核对了现有 RAG 契约。
- 编制 `docs/project/agent-backend-action-handbook.md`，区分已确认方向与建议方案；项目计划将 Web Demo 后移。
- 纳入独立方案审阅：单 Agent 起步、传递 RAG 澄清/失败状态、区分 MCP/Skill/生成引擎、任务和文件闭环、避免过早引入队列。
- 文档交付检查：行动手册及三个规划文件的本地链接检查未发现断链，规划文件差异格式检查通过；手册包含分阶段验收与可复制到实施窗口的交接文本。
- 本轮仅更新规划 Markdown。未开发 Agent/PPT、未迁移部署、未操作数据库或调用回答模型；文档变更不重复运行代码测试。上轮审查结果为 77 passed、Ruff 通过，真实服务当时因 Docker 引擎不可连接未复验。
- 工具记录：受限终端与旧文件补丁读取受 ACL 限制；新文档创建成功，旧文档首次更新未执行，随后改用经授权的本机标准补丁入口。

## 2026-08-16

- 初始化 Spec Coding 项目根目录 urban-renewal-agent。
- 建立产品、规格、架构、决策、研究、代码、数据、评测和基础设施的目录边界。
- 创建政策 RAG 最小闭环的首份规格，尚未开始实现代码。

## 2026-08-17

- 完成已审核政策资料的 MySQL 入库规格、写入计划和事务性 repository。
- 新增 MySQL 迁移 002_add_version_amendment_date.sql，保存资料的最后修正日期。
- 新增 MySQL 入库单元测试：审核门槛、文档和文本块哈希校验、条文标签映射、成功提交、失败回滚与失败运行记录。
- 使用 Python 3.10.9 项目虚拟环境完成验证：20 passed、ruff check src tests 通过。
- 执行只读 mysql_cli plan：6 份文档、332 个结构段、348 个文本块；未连接或写入真实 MySQL。

- 已在本机 MySQL 8.0.12 执行两份迁移并真实写入：6 份文档、6 个版本、332 个结构段、348 个文本块、6 条成功入库记录。
- 真实集成发现并修复 ingestion_runs 外键顺序问题；失败时未留下半写入数据。
- config.py 支持从 Git 忽略的 .env 读取本地配置，且系统环境变量优先；对应测试已通过。

## 2026-08-18

- 已确认并创建 Spec 0007：MySQL 精确政策检索与依据卡片。
- 发现可信检索缺口：审核日期尚未写入 MySQL；计划新增 migration 003 并在检索结果中返回最后核验日期。
- 检索首轮测试发现 Protocol 导入位置与 API 文件转义符问题；未访问数据库，已针对性修复。
- 尝试执行 migration 003 与审核日期同步时，MySQL 127.0.0.1:3306 返回连接拒绝（2003）；未执行数据库变更，等待本地 MySQL 再次启动后继续。
- migration 003 已执行，documents 表新增 last_verified_at；已重同步 6 份已审核资料。
- 已完成 GET /search：标准号、文件线索加条款号、单独条款号歧义提示均通过真实 MySQL 验证。
- 完整测试 26 passed，Ruff 通过；最终 MySQL 为 6 文档、6 版本、332 结构段、348 文本块、12 条成功入库审计。

- 已创建并确认 Spec 0008（Milvus 语义检索与向量索引）。新增向量数据契约、索引规划服务、语义检索服务、本地 BGE 嵌入适配器和 Milvus repository；所有外部依赖均采用惰性加载，测试使用 fake client。
- Milvus 模块单元测试：8 passed；Ruff：通过。真实 Milvus、真实模型下载与 348 个文本块写入尚未执行，待用户确认后检查服务状态。
- 真实环境准备：Milvus Docker 组件已启动且 127.0.0.1:19530 可连接。首次安装 `sentence-transformers` 时在下载 PyTorch（约 122 MB）阶段未完成；`pip show` 确认 sentence-transformers、torch、transformers 均未安装。下一步改用详细日志诊断，不重复盲目安装。
- Milvus 写后刷新测试首次失败：测试 fake 缺少 flush_calls 字段，真实代码未受影响；已补齐 fake 后重跑全量测试。

- Milvus 真实语义检索已完成：本机 Milvus 服务和项目数据库初始化成功；已安装 sentence-transformers / torch / transformers 并验证 BGE 返回 512 维；MySQL 只读预演 348 条，Milvus 中最终可见且唯一的 chunk_id 均为 348；真实自然语言召回后已成功 MySQL 回查。
- 新增写后 flush，避免 Milvus 后台持久化延迟导致命令结束时统计行数为 0。相关单元测试已补齐，全量验证为 39 passed、Ruff 通过。
- 终验命令转义曾导致一次 Python SyntaxError；这是只读统计命令的 PowerShell 引号问题，不影响数据。改用无嵌套引号表达式后确认：Milvus 可见记录 348，唯一记录 348。

- RRF 混合检索已完成：新增 Spec 0009、混合数据契约与应用服务；MySQL repository 支持按 Milvus chunk_id 只读回查完整依据卡；新增 GET /hybrid-search，保留 GET /search 不变。歧义条款不调用语义检索，Milvus 故障安全降级。
- 真实 API 验证成功：/hybrid-search 返回 HTTP 200、hybrid 模式、3 张完整 MySQL 依据卡；首条来自 GB 50180-2018 的语义召回回查。全量测试 47 passed，Ruff 通过。
- 受约束回答安全骨架已完成：新增 Spec 0010、受约束回答数据契约、提示词构造、引用格式与允许 ID 校验、OpenAI-compatible 适配器和 GET /answer。模型未配置时安全返回 model_unavailable；歧义和无依据时不调用模型。
- 真实 /answer 安全验证成功：正常问题返回 model_unavailable + 3 张依据卡；第十条返回 clarification_needed。全量测试 57 passed，Ruff 通过；真实模型调用待用户选择供应商并填写本地 .env。
- DeepSeek 供应商已选择：已将 .env.example 预设为 https://api.deepseek.com + deepseek-chat，并新增本地配置说明。等待用户在 Git 忽略的 .env 填写 Key 后执行首次真实 /answer 验证。

- 提示词长度规则替换首次未命中，新增测试因此失败；已改用正则精确替换规则，待重新验证。

- 新增受约束回答评测集的首次单测：4 项通过、1 项失败。原因是测试将完整失败原因误作精确元素比对；评测实现本身已正确返回包含 `no chunk_id citation` 的解释，待将断言改为包含匹配后重跑。

- 评测命令首次预演发现规格与实现不一致：规格写明 --dry-run，运行器只实现了“无参数默认预演”。未发起任何模型调用；待补齐显式参数并加回归测试。
- 为 --dry-run 新增的 CLI 回归测试首次失败：此前文件换行从 CRLF 变为 LF，导致导入替换未命中，测试缺少 subprocess/sys 导入。改用与换行无关的正则定位后重跑。
- 完成受约束回答评测功能的零费用收尾：显式 --dry-run 已可用，评测模块 6 passed、全项目 62 passed、ruff 通过，预演正确加载 6 道题且未调用模型。已同步 README、架构文档与评测记录；真实 6 题 DeepSeek 批量评测待用户明确授权。
- 最终回归验证：全量测试 63 passed，ruff check src tests evals 通过。零费用预演记录已修正为最终测试数字。
- 用户已授权真实 6 题评测；进程结束但工具通道没有返回本应打印的 JSON，未显示错误文本。为防止后续记录丢失，待为运行器补齐 --output 持久化能力；不在未获再次确认的情况下重复产生 6 次模型调用费用。
- 为评测结果保存功能首次改写源码时，PowerShell 单引号把换行标记写成字面量，导致测试收集时报 SyntaxError；未触发模型调用。已改用显式字符替换为真实换行，待重跑。
- 真实运行结果防丢失改造完成：新增 --output JSON 持久化、对应单测；评测模块 7 passed、项目全量 64 passed、ruff 通过。第一次真实运行没有可读取输出，未得出通过率；等待用户确认是否接受带结果文件的重跑。
- 两次真实评测均未返回结果文件，且本地配置诊断已确认 MySQL、Milvus 和 LLM 配置均存在。改用不同策略：运行器将逐题输出并在开始及每题完成后增量写入 JSON，避免长时间静默或中断时丢失结果；待本地测试通过后再请求新的计费授权。
- 逐题保存功能的测试导入改写再次因 PowerShell 单引号写入字面量换行而触发 SyntaxError；未执行任何模型调用。已按前次已验证方式用显式字符替换修复，待重跑。
- 为避免第三次重复静默失败，已实现逐题 case_started/case_completed 事件和每题后增量 JSON 保存；评测模块 8 passed、项目全量 65 passed、ruff 通过。真实运行仍待新的明确费用授权。
- 最终可观测真实评测完成：结果文件 run_state=completed，4/6 通过。eval-001/002/003/005 通过；eval-004 未进入 insufficient_evidence，eval-006 引用格式校验失败。两个失败均被 citation_validation_failed 安全拦截，未交付未经引用校验的内容。详见 docs/project/grounded-answer-evaluation-run-2026-08-18.md。
- README 已链接真实评测记录；阶段 4 继续保持 in_progress，下一步是针对 eval-004 与 eval-006 的问答质量校准，而非掩盖当前 4/6 结果。
- 已根据用户确认创建 Spec 0012：无精确依据时应用 0.70 语义证据门槛；首次缺引用才允许一次同证据范围的格式修复，未知引用不重试。真实回归仅重跑 eval-004/eval-006，另行征求费用确认。
- Spec 0012 首次定向测试：23 项通过、1 项失败。原因是修复提示测试断言的中文短语顺序与实现不一致，生成与引用校验逻辑已通过；已改为断言第二次提示仍含唯一允许的 chunk_id，待重跑。
- Spec 0012 实现与本地收尾完成：0.70 纯语义证据门槛、一次同证据引用修复、未知引用不重试；定向 24 passed、全量 72 passed、ruff 通过。新增两题真实校准回归集和验证记录，等待用户确认至多 3 次 DeepSeek 调用。
## 2026-08-19

- 用户确认运行两题真实校准回归。第 1 题开始前 MySQL 127.0.0.1:3306 拒绝连接（OperationalError 2003），结果文件保持 run_state=running、0/0；未进入模型生成，未产生本轮 DeepSeek 调用。后续只读检查确认 3306 无监听、无 MySQL Windows 服务，Docker Desktop 守护进程也未运行。待用户启动本地 MySQL 后重跑。
- MySQL 启动后继续两题真实校准回归：calibration-001 通过（insufficient_evidence）；calibration-002 因 Milvus 19530 未监听而走 keyword_only 降级，返回 insufficient_evidence。该 1/2 不是 Spec 0012 的质量结果，不能与 4/6 评测比较。端口检查确认 Milvus 未运行；待用户恢复 Milvus 后重新执行两题。
- 同轮尝试的 Python 单行语义诊断因 try/except 语法不能以分号串接而 SyntaxError；端口检查已经定位故障，未调用 DeepSeek。
- 2026-08-19 MySQL 与 Milvus 恢复后完成两题真实校准回归：1/2 通过。calibration-001 正确 insufficient_evidence；calibration-002 检索恢复但首答与一次同证据引用修复均未产生合法 chunk_id，最终 citation_validation_failed，安全拦截有效。下一步需评估结构化引用输出契约，不再仅加自由文本提示词。
- 用户确认以结构化引用输出解决自由文本引用不稳定问题。已创建 Spec 0013：模型仅输出 claims/text/citation_ids JSON；格式错误允许一次同证据修复，未知 ID 不重试，程序校验后统一渲染。真实回归仅重跑 calibration-002，另行确认费用。
- Spec 0013 首次定向测试在测试收集阶段失败：缺引用 JSON 样例少了一个关闭括号，未执行实现、未调用模型。已修正测试数据语法，待重跑。
- Spec 0013 全量测试 75 passed。首次零模型端到端验证中，假生成器的正则提取 chunk_id 写法转义失衡；检索与业务代码未失败、未调用模型。已改用字符串切分后重跑。
- Spec 0013 实现与本地收尾完成：结构化 JSON 契约、逐项 ID 校验、一次同依据修复、未知 ID 拦截；定向 17 passed、全量 75 passed、ruff 通过，真实检索+假结构化生成器端到端 grounded。已同步 README、架构、评测说明与验证记录；等待用户确认最多 2 次 DeepSeek 回归。
- 结构化引用真实回归完成：结果文件 run_state=completed，2/2 通过。calibration-001 保持模型前拒答；calibration-002 成功 grounded，证明 claims/citation_ids JSON 经程序校验和渲染后解决自由文本漏引用问题。完整 6 题尚未在新契约下重跑，阶段 4 保持 in_progress。
- 结构化引用完整 6 题真实回归完成：5/6。eval-001/003/004/005/006 通过；eval-002 为 GB 50180-2018 第十条，标准号单独精确命中但该标准当前无“第十条”结构标签，组合查询安全返回 insufficient_evidence。零模型验证显示“中华人民共和国城乡规划法第十条”命中 1 条真实条文；待用户确认更新评测题后仅重跑该题。

- 用户要求只完成阶段 4，随后转入代码理解教学。已将 eval-002 修订为“中华人民共和国城乡规划法第十条”，并同步规格说明；下一步为零费用预演，之后完成最终完整回归验收，不扩展任何新产品能力。
- 阶段 4 最终完整回归首次执行完成但仅 3/6：运行时 `MILVUS_COLLECTION` 来自本地旧配置，指向不存在的 `document_chunks_v1`；实际索引为 `document_chunks_bge_small_zh_v1`。系统安全降级，没有捏造依据；eval-002 已验证通过。已在 Spec 0008 补充“集合名、嵌入模型、维度共同版本化”的运行时一致性约束。不会读取或修改 .env；下次验收将用进程级环境变量临时指定当前集合。
- 阶段 4 最终验收完成：在正确的进程级 Milvus 集合名下，完整公开 6 题结果文件为 completed、6/6 通过；第 6 题亦单独补跑 1/1 通过。最终同步测试为 75 passed、Ruff 通过。阶段 4 标记 complete；按用户要求不再新增任何产品功能，后续只做代码理解讲解。
- 本轮阶段 4 文档收尾的工具记录：`apply_patch` 受 Windows 文件 ACL 限制未能读取，首次 PowerShell 追加中文文本也因引号解析失败；均在执行评测前中止、未影响代码、数据或模型调用。后续使用受控 UTF-8 文件写入完成记录，并通过格式核对。

## 2026-08-24：可信性与运行硬化

- **状态：** in_progress
- 用户确认先完成仓库安全、审核元数据持久化、API 运行时复用和开发验证，再开始 Web Demo。
- 已确认：不删除 `tmp-diagram-export/`，不读取其中的浏览器会话内容，不自动合并远端分支。
- 环境记录：常规补丁工具受 Windows ACL 限制无法读取项目文件；改用逐目标校验、最小范围的受控 UTF-8 编辑路径。

### 实施：审核元数据与 API 运行时（待验证）
- 已新增 migration 004：审核状态与证据层采用保守默认值。
- 已让受控入库把审核清单的 `review_status` 和 `layer` 写入 MySQL；向量源 SQL 只读取 `active + approved + policy_compliance` 资料。
- 已将 FastAPI 依赖组装移入生命周期运行时；每个生命周期复用一套检索服务和嵌入器实例。
- 已补充相关测试、开发安装说明、CI 工作流与临时浏览器目录忽略规则。
- 待办：运行定向测试、完整测试和 Ruff；迁移执行前先核对本机 MySQL 当前 schema。
- 错误记录：一次受控编辑脚本因 PowerShell 条件表达式语法错误而在解析阶段中止，未写入任何文件；已改为分步布尔检查后成功执行。

### 验证与数据库迁移准备
- 完整验证：`77 passed`；`ruff check src tests evals scripts` 通过；`pip check` 通过。
- 迁移前的只读数据库探测未能连接 `127.0.0.1:3306`（MySQL 连接被拒绝）。端口未监听、未发现 MySQL/MariaDB Windows 服务，Docker Desktop 守护进程也未运行。
- 结论：migration 004 文件和重同步代码已就绪，但未执行真实数据库 schema 变更、未重写任何资料、未重建 Milvus 索引。等待本地 MySQL 可用后，再按“迁移 → 受控 approved 清单重同步 → dry-run 索引 → 验证”执行。

## 2026-08-27：硬化闭环验证与死代码清理

- **状态：** complete
- 同日早些时候的会话已恢复 Milvus 容器、新建 `urban-renewal-mysql` 容器，并按 001–004 顺序执行全部迁移与受控 approved 重同步（见 `docs/project/trusted-metadata-runtime-real-verification-2026-08-27.md` 前半部分）；本轮复核确认 6 份文档均为 `active + approved + policy_compliance`，`.env` 集合名已由用户手动同步为 `document_chunks_bge_small_zh_v1`，配置漂移待办关闭。
- 向量资格过滤真实验证：正向 dry-run `candidates: 348`；临时将《城乡规划法》置为 `unreviewed` 后降为 278（348 − 70），证明过滤在真实 SQL 中生效；恢复后复核 348。数据库无残留变更。
- Milvus 集合 `document_chunks_bge_small_zh_v1` 为 348 行、348 唯一 chunk_id，与 MySQL 向量源一致，无需重建索引。
- 死代码清理：删除从未接线的 `redis_cache.py`，同步移除 `config.py` 的 `redis_url`、测试构造参数与 `.env.example` 的 `REDIS_URL`。
- 最终回归：77 passed；ruff 全部通过。
## 2026-08-28：文档与架构基线同步

- 完成全项目文档一致性审查后，已同步 README、项目计划、源码/基础设施说明、核心规格、架构概览与面试手册；保留按日期记录的历史验证证据。
- 新增 ADR 0002，正式记录当前 Demo 不使用 Redis；旧代码架构图已标为历史快照，当前导览改用 CodeGraph 和新架构图。
- 使用 Archify 基于 CodeGraph 核对的真实调用关系交付 `docs/architecture/urban-renewal-agent-current-architecture.html` 与同名 JSON 定义。展示级验证 9/9 通过、0 错误/0 警告；1440×900 至 2048×1320 视觉检查无溢出。
- 工具记录：常规 `apply_patch` 在 Windows ACL 下无法读取既有文件；改用最小范围 UTF-8 编辑。一次规格替换因旧集合名出现两次而被保护性匹配规则中止，随后按两处显式处理完成；未影响代码或数据。

## 2026-09-19：F1 审计与 A5 预览复核

- 初始离线回归为 `149 passed in 7.78s`；随后补齐 LoRA 成功训练的 adapter 目录、训练步数、训练损失、开发集数值指标和设备审计，测试 split 继续严格排除。
- 为该契约新增纯内存 fake runner 回归；最终完整项目为 `150 passed in 3.66s`，Ruff、Compose `--no-interpolate` 和差异空白检查通过。
- 未下载模型、初始化 GPU、训练、写入数据库、发送 A2A 任务或启动服务。
- 已定位 6 张本地 PPT 预览，但图像读取仍受 Windows deny-read ACL 拒绝；自动结构/渲染检查不替代人工逐页目检。
- 工具记录：新增 fake 组件首次缺少模型工厂接口，已修正；多个零上下文补丁因行数计算错误在写入前拒绝，最终按精确行数写入，无运行时影响。

## 2026-09-19：F2 本地 PEFT adapter 接入

- 新增惰性 `LocalPeftPolicyDecisionModel`：从 F1 训练 metadata 读取实际基座与 adapter ID，以 `local_files_only` 加载本地权重；缺少 metadata/依赖/缓存时安全失败，绝不静默调用远端或下载。
- Policy Agent 的唯一构造点通过显式 provider 选择该 adapter；Compose 使用专用含 `training` extra 的 Policy 镜像，并只读挂载 adapter 目录。
- 定向本地回归 `6 passed`，Ruff、Compose 静态配置和差异检查通过；未构建镜像、加载模型、使用 GPU、训练、联网或启动服务。
- 全量离线复验：`156 passed in 6.50s`，Ruff、Compose `--no-interpolate` 与差异空白检查通过；未构建镜像或加载任何权重。
- 无密钥预检现在按 `M1_POLICY_MODEL_PROVIDER` 分支识别远端与 `local_peft` 配置；两种分支定向 `4 passed`，当前宿主仍只报告配置缺失，不读取任何值。
- 本轮最终全量离线复验：`158 passed in 4.38s`；Ruff、Compose `--no-interpolate` 与差异空白检查通过。
- 新增 Policy 服务构造回归，确认 `local_peft` 指向不存在的 adapter 目录时，服务启动阶段不读取 adapter、不加载权重；实际请求才会安全校验。
- 本轮全量离线复验：`159 passed in 4.47s`；Ruff、Compose `--no-interpolate` 与差异空白检查通过。
- 已将 6 张本地 PPT 预览复制到临时目录；原件未变，但图像查看器对原目录和临时副本均返回 Windows deny-read ACL，人工逐页验收继续阻断。
- 未采用绕过访问控制的读取方式；A5 自动结构与渲染验证仍不能替代人工目检。

## 2026-09-19：F2 adapter 标识规范化保护
- 常规补丁仍被 Windows deny-read ACL 拒绝；三次提升权限补丁均由 Git 在写入前拒绝，未改动文件。
- 已针对 metadata 中带空格的 `base` adapter 标识补充回归，并收紧为先规范化、后拒绝基线标识；不会加载任何模型。
- 定向回归 `9 passed in 1.25s`；Ruff 与差异空白检查通过。
- 全项目离线回归 `160 passed in 4.45s`，Compose `--no-interpolate` 配置检查通过；未构建或启动容器、未加载模型或访问外部服务。

## 2026-09-19：F0 审核提升清单
- 常规补丁仍被 Windows deny-read ACL 拒绝；多次提升权限补丁因 diff header 或 hunk 计数错误均在写入前被 Git 拒绝。
- 首次写入后的定向回归发现审核清单 helper 漏写字典结束行；测试收集已中止，未提升任何候选、未创建训练数据或调用模型。
- Windows 候选文件的换行在落盘时可能变化；审核清单现对原始文件字节计算 SHA-256，而不是对内存字符串计算。
- 新增可选 `--audit-destination`：只在人工已批准的候选被提升后写入最小审计清单，拒绝覆盖目标或清单，任何失败会清理本次新建输出。
- 帮助页验证包含该选项；全项目离线回归 `161 passed in 5.15s`，Ruff、Compose `--no-interpolate` 和差异空白检查通过；未运行提升、训练、模型或容器。

## 2026-09-19：D0 演示预验收索引
- 新增 `docs/project/d0-evidence-index-2026-09-19.md`，将真实验证、安全故障传播、本地模拟/结构验证和待完成条件分开列示。
- 无密钥联调就绪检查仍显示 A2A 令牌、专属模型配置均缺失，训练数据也未达到门槛；未读取值、连接服务或启动真实链路。
- 现阶段所有不依赖人工审核、可见性目检、标准本机配置或真实模型调用的本地交付已继续推进；D0 保持 pending，不能据此宣称项目完成。
- 为审核清单不可覆盖路径补测试时，常规补丁继续被 Windows deny-read ACL 拒绝；未写入文件、未触发候选提升或其他外部副作用。
- 改用精确定位的最小补丁继续本地回归加固。
- 新增回归：已有审核清单时提升函数在读取候选前拒绝，训练输出不存在且既有清单保持原样；定向 `4 passed`。
- 本轮两个审核流程文件已用 Ruff 格式化并范围复核。全库 `ruff format --check` 仍报告 46 个既有未格式化文件，未将无关批量重排混入改动。
- 全项目离线回归 `162 passed in 4.30s`，Ruff 检查、Compose `--no-interpolate` 和差异空白检查通过；未运行训练、模型、候选提升或容器。
