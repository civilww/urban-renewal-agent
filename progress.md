# 开发进度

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