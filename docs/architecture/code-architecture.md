# Urban Renewal Agent 代码结构图

> **历史快照，勿作为当前代码导览。** 此图生成于 2026-08-18，仍包含已移除的 Redis 模块和当时尚未完成的 API 链路。当前实现请使用 [`urban-renewal-agent-current-architecture.html`](urban-renewal-agent-current-architecture.html) 与 CodeGraph。

> 生成日期：2026-08-18。覆盖范围：`src/urban_renewal_agent/` 全部 17 个 py 文件、`scripts/init_resources.py`、`tests/unit/` 7 个测试文件。
> 可视化版：同目录 `code-architecture.html`，双击用浏览器打开即可交互查看（需联网加载 mermaid.js）。
> PNG 版（高清，可放大）：`code-architecture-1-overview.png`、`code-architecture-2a-document-ingestion-chain.png`、`code-architecture-2b-mysql-write-chain.png`、`code-architecture-3a-retrieval-and-cache.png`、`code-architecture-3b-api-and-resources.png`。
> 本文件内的 mermaid 代码块可直接在 GitHub / Typora / Obsidian / VS Code(mermaid 插件) 中渲染。

## 图例

| 元素 | 含义 |
|---|---|
| 实线箭头 | 函数调用 / 数据流（A 调用 B） |
| 虚线箭头 | 单元测试覆盖目标 |
| 带调用签名标注的边 | **关键外部包调用**（如 `pymysql.connect(host=, ...)`） |
| `subgraph` | 一个 py 文件；节点为该文件的 `class` / `def`，中文说明"这里干嘛了" |

---

## 图 1 · 模块总览（文件级，文档名称为节点）

```mermaid
flowchart LR
  subgraph ENTRY["入口层"]
    A_API["api/main.py<br/>FastAPI 健康检查入口"]
    A_CLI["ingestion/cli.py<br/>文档入库 CLI"]
    A_MCLI["ingestion/mysql_cli.py<br/>MySQL 写入 CLI"]
    A_SCRIPT["scripts/init_resources.py<br/>建库脚本"]
  end
  subgraph APP["应用层 application（用例编排）"]
    AP_ING["document_ingestion.py<br/>文档入库用例"]
    AP_MY["mysql_ingestion.py<br/>审核后写入计划"]
    AP_RET["retrieval_policy.py<br/>检索策略纯逻辑"]
  end
  subgraph DOM["领域层 domain（纯数据契约）"]
    D_MODELS["models.py<br/>检索模型"]
    D_ING["ingestion_models.py<br/>入库模型"]
    D_MY["mysql_ingestion_models.py<br/>MySQL 写入契约"]
    D_LEGAL["legal_structure.py<br/>法条模型"]
  end
  subgraph INF["基础设施层 infrastructure（外部 I/O）"]
    I_PARSER["document_parsers.py<br/>多格式文档解析"]
    I_STRUCT["structured_sections.py<br/>条文结构化适配"]
    I_LEGAL["legal_structure.py<br/>条文保守抽取"]
    I_OUT["ingestion_output.py<br/>JSONL 落盘"]
    I_REPO["mysql_ingestion_repository.py<br/>MySQL 事务仓储"]
    I_REDIS["redis_cache.py<br/>Redis 缓存适配"]
  end
  subgraph CFG["配置"]
    C_CFG["config.py<br/>AppSettings 运行时配置"]
  end
  subgraph EXT["外部依赖"]
    EXT_MYSQL[("MySQL 8.0")]
    EXT_MILVUS[("Milvus")]
    EXT_REDIS[("Redis")]
    EXT_PARSER["pypdf / python-docx<br/>python-pptx"]
  end
  subgraph TST["测试 tests/unit（7 文件 21 用例）"]
    T_ALL["全部通过"]
  end

  A_CLI --> AP_ING
  A_CLI --> I_OUT
  A_MCLI --> AP_MY
  A_MCLI --> I_REPO
  A_MCLI --> C_CFG
  A_SCRIPT --> C_CFG
  AP_ING --> I_PARSER
  AP_ING --> I_STRUCT
  AP_ING --> D_ING
  AP_MY --> D_MY
  AP_RET --> D_MODELS
  I_PARSER --> D_ING
  I_PARSER --> EXT_PARSER
  I_STRUCT --> I_LEGAL
  I_LEGAL --> D_LEGAL
  I_OUT --> D_ING
  I_REPO --> D_MY
  I_REPO --> C_CFG
  I_REPO --> EXT_MYSQL
  I_REDIS --> EXT_REDIS
  A_SCRIPT --> EXT_MYSQL
  A_SCRIPT --> EXT_MILVUS
  C_CFG -.读取.-> EXT_MYSQL
  T_ALL -.测试.-> AP_ING
  T_ALL -.测试.-> AP_MY
  T_ALL -.测试.-> AP_RET
  T_ALL -.测试.-> I_PARSER
  T_ALL -.测试.-> I_STRUCT
  T_ALL -.测试.-> I_LEGAL
  T_ALL -.测试.-> I_REPO
  T_ALL -.测试.-> C_CFG
  T_ALL -.测试.-> A_API
```

---

## 图 2a · 文档解析入库链（函数级）

```mermaid
flowchart TB
  subgraph CLIS["ingestion/cli.py ｜ 入库 CLI"]
    CLI_parser["build_parser()<br/>定义 ingest 子命令"]
    CLI_main["main()<br/>解析参数并执行入库"]
  end

  subgraph APING["application/document_ingestion.py ｜ 文档入库用例"]
    APING_opts["IngestionOptions.__post_init__<br/>校验 chunk_size≥100、overlap 合法"]
    APING_ingest["DocumentIngestionService.ingest()<br/>发现→校验→解析→分类→切块"]
    APING_one["_ingest_one()<br/>单文件：哈希→ID→分层→解析→切块"]
    APING_discover["_discover_files()<br/>rglob 发现支持后缀文件"]
    APING_hash["_file_hash()<br/>sha256 流式哈希"]
    APING_sid["_stable_id()<br/>uuid5 可复现 ID"]
    APING_smime["_safe_mime_type()<br/>失败兜底 octet-stream"]
    APING_layer["_classify_layer()<br/>研究/政策资料分层"]
    APING_dtype["_classify_document_type()<br/>法律/办法/标准/指南"]
    APING_chunks["_make_chunks()<br/>组装块并保留原文定位"]
    APING_loc["_text_location()<br/>页码+字符区间定位"]
    APING_split["split_text()<br/>边界感知滑动切分"]
    APING_break["_preferred_break()<br/>后半段找可读边界"]
  end

  subgraph PARSER["infrastructure/document_parsers.py ｜ 多格式解析器"]
    PARSER_mime["mime_type_for()<br/>后缀→MIME 映射"]
    PARSER_parse["parse_document()<br/>按后缀分发解析器"]
    PARSER_ptxt["_parse_text()<br/>txt/md 解析"]
    PARSER_readfb["_read_text_with_fallbacks()<br/>utf-8/gb18030 依次解码"]
    PARSER_ppdf["_parse_pdf()<br/>校验签名并逐页提取"]
    PARSER_pdocx["_parse_docx()<br/>段落+表格提取"]
    PARSER_tablerows["_table_rows()<br/>表格行转文本"]
    PARSER_ppptx["_parse_pptx()<br/>逐页形状文本提取"]
    PARSER_office["_validate_office_package()<br/>OpenXML 包结构校验"]
    PARSER_fromsec["_document_from_sections()<br/>组装 ParsedDocument"]
    PARSER_err["DocumentParseError 等<br/>带错误码解析异常"]
  end

  subgraph ISTRUCT["infrastructure/structured_sections.py ｜ 结构化适配"]
    ISTRUCT_struct["structure_sections()<br/>条文拆条+ordinal 重排"]
  end

  subgraph ILEGAL["infrastructure/legal_structure.py ｜ 条文保守抽取"]
    ILEGAL_extract["extract_legal_clauses()<br/>行首 第X章/节/条 正则抽取"]
    ILEGAL_state["_OpenClause<br/>解析中间状态"]
    ILEGAL_close["_close_clause()<br/>关闭条文并落盘"]
    ILEGAL_norm["_normalise_label()<br/>标签去空白"]
  end

  subgraph IOUT["infrastructure/ingestion_output.py ｜ JSONL 落盘"]
    IOUT_write["write_ingestion_result()<br/>时间戳快照落盘"]
    IOUT_jsonl["_write_jsonl()<br/>JSON 逐行写出"]
  end

  subgraph DOMING["domain/ingestion_models.py ｜ 入库领域契约"]
    DING_sec["ParsedSection(dataclass)<br/>源文本节+页码/条标签"]
    DING_doc["ParsedDocument(dataclass)<br/>切块前解析结果"]
    DING_record["DocumentRecord.to_dict()<br/>审计记录序列化"]
    DING_chunk["ChunkRecord.to_dict()<br/>块+精确原文定位"]
    DING_result["IngestionResult.summary<br/>统计摘要"]
  end

  subgraph DLEGAL["domain/legal_structure.py ｜ 法条领域模型"]
    DLEGAL_clause["LegalClause.location_label<br/>条文+章/节/条定位"]
  end

  subgraph TESTS["tests/unit ｜ 单元测试"]
    T_ing["test_document_ingestion<br/>稳定ID/坏PDF/研究隔离/切块"]
    T_legal["test_legal_structure<br/>章条抽取与归属"]
    T_struct["test_structured_sections<br/>条文拆分适配"]
  end

  subgraph EXT["外部包与标准库"]
    EXT_argparse[("argparse<br/>ArgumentParser")]
    EXT_hashlib[("hashlib<br/>sha256()")]
    EXT_uuid[("uuid<br/>uuid5")]
    EXT_re[("re<br/>match()")]
    EXT_json[("json<br/>dumps")]
    EXT_datetime[("datetime<br/>now(timezone.utc)")]
    EXT_zip[("zipfile<br/>ZipFile()")]
    EXT_pypdf[("pypdf<br/>PdfReader()")]
    EXT_docx[("python-docx<br/>Document()")]
    EXT_pptx[("python-pptx<br/>Presentation()")]
  end

  CLI_main --> CLI_parser
  CLI_parser -->|"ArgumentParser / add_subparsers"| EXT_argparse
  CLI_main --> APING_opts
  CLI_main -->|"ingest(input_dir=, options=)"| APING_ingest
  CLI_main -->|"write_ingestion_result(result=, output_root=)"| IOUT_write

  APING_ingest --> APING_discover
  APING_ingest --> APING_one
  APING_ingest --> DING_result
  APING_one --> APING_hash
  APING_one --> APING_sid
  APING_one --> APING_layer
  APING_one --> APING_dtype
  APING_one -->|"mime_type_for(path)"| PARSER_mime
  APING_one -->|"parse_document(path)"| PARSER_parse
  APING_one -->|"structure_sections(sections)"| ISTRUCT_struct
  APING_one --> APING_smime
  APING_one --> APING_chunks
  APING_one --> DING_record
  APING_chunks --> APING_split
  APING_chunks --> APING_loc
  APING_chunks --> APING_sid
  APING_chunks --> DING_chunk
  APING_split --> APING_break
  APING_hash -->|"sha256() + path.open('rb')"| EXT_hashlib
  APING_sid -->|"uuid5(NAMESPACE_URL, ...)"| EXT_uuid

  PARSER_parse --> PARSER_mime
  PARSER_parse --> PARSER_ptxt
  PARSER_parse --> PARSER_ppdf
  PARSER_parse --> PARSER_pdocx
  PARSER_parse --> PARSER_ppptx
  PARSER_ptxt --> PARSER_readfb
  PARSER_ppdf -->|"PdfReader(str(path))<br/>page.extract_text()"| EXT_pypdf
  PARSER_pdocx -->|"Document(str(path))<br/>.paragraphs / .tables"| EXT_docx
  PARSER_ppptx -->|"Presentation(str(path))<br/>slide.shapes 文本"| EXT_pptx
  PARSER_pdocx --> PARSER_tablerows
  PARSER_pdocx --> PARSER_office
  PARSER_ppptx --> PARSER_office
  PARSER_office -->|"ZipFile(path) → namelist()"| EXT_zip
  PARSER_ptxt --> PARSER_fromsec
  PARSER_ppdf --> PARSER_fromsec
  PARSER_pdocx --> PARSER_fromsec
  PARSER_ppptx --> PARSER_fromsec
  PARSER_fromsec --> DING_sec
  PARSER_fromsec --> DING_doc
  PARSER_parse -.抛出.-> PARSER_err

  ISTRUCT_struct -->|"extract_legal_clauses(text)"| ILEGAL_extract
  ISTRUCT_struct --> DING_sec

  ILEGAL_extract --> ILEGAL_state
  ILEGAL_extract --> ILEGAL_close
  ILEGAL_extract --> ILEGAL_norm
  ILEGAL_extract -->|"_CHAPTER.match(line)<br/>_SECTION.match(line)<br/>_ARTICLE.match(line)"| EXT_re
  ILEGAL_close --> DLEGAL_clause

  IOUT_write --> IOUT_jsonl
  IOUT_write -->|"datetime.now(timezone.utc)<br/>.strftime('%Y%m%dT%H%M%SZ')"| EXT_datetime
  IOUT_jsonl -->|"json.dumps(ensure_ascii=False,<br/>sort_keys=True)"| EXT_json

  T_ing -.覆盖.-> APING_ingest
  T_legal -.覆盖.-> ILEGAL_extract
  T_struct -.覆盖.-> ISTRUCT_struct
```

---

## 图 2b · 审核后 MySQL 写入链（函数级）

```mermaid
flowchart TB
  subgraph CFG["config.py ｜ 运行时配置"]
    C_dotenv["load_local_dotenv()<br/>.env 兜底，系统变量优先"]
    C_fromenv["from_environment()<br/>getenv 读取全部配置"]
    C_missing["missing_resource_setup_values()<br/>缺失配置检查"]
  end

  subgraph MCLIS["ingestion/mysql_cli.py ｜ MySQL 写入 CLI"]
    MCLI_parser["build_parser()<br/>plan / write 子命令"]
    MCLI_main["main()<br/>plan 只预览；write 需 --confirm-write"]
  end

  subgraph APMY["application/mysql_ingestion.py ｜ MySQL 写入计划用例"]
    APMY_load["load_approved_documents()<br/>只读 approved+政策记录"]
    APMY_build["build_write_plan()<br/>哈希校验后构建计划"]
    APMY_bdoc["_build_document_write()<br/>三重哈希校验+组装"]
    APMY_sections["_build_sections()<br/>块去重出结构段"]
    APMY_heading["_heading_for()<br/>章/节标题拼接"]
    APMY_city["_city_for_jurisdiction()<br/>national→全国"]
    APMY_read["_read_jsonl()<br/>逐行 json.loads"]
    APMY_sid["_stable_id()<br/>uuid5 生成 ID"]
    APMY_required["_required()<br/>必填非空校验"]
    APMY_optional["_optional_*()<br/>可选字段/日期解析"]
  end

  subgraph IREPO["infrastructure/mysql_ingestion_repository.py ｜ MySQL 事务仓储"]
    IREPO_init["__init__(connection_factory=None)<br/>依赖注入连接工厂"]
    IREPO_writeplan["write_plan(plan)<br/>逐文档全提交/全回滚"]
    IREPO_connect["_connect()<br/>utf8mb4 事务连接"]
    IREPO_wdoc["_write_document()<br/>单文档事务 5 步写入"]
    IREPO_startrun["_start_run()<br/>ingestion_runs 置 running"]
    IREPO_upsertdoc["_upsert_document()<br/>documents 幂等写"]
    IREPO_upsertver["_upsert_version()<br/>document_versions"]
    IREPO_upsertsec["_upsert_section()<br/>document_sections"]
    IREPO_upsertchunk["_upsert_chunk()<br/>document_chunks"]
    IREPO_finish["_finish_run()<br/>UPDATE 置 succeeded"]
    IREPO_failure["_record_failure()<br/>回滚后独立审计"]
  end

  subgraph DMY["domain/mysql_ingestion_models.py ｜ MySQL 写入契约"]
    DMY_sec["MysqlSectionWrite(dataclass)<br/>sections 行契约"]
    DMY_chunk["MysqlChunkWrite(dataclass)<br/>chunks 行契约"]
    DMY_doc["MysqlDocumentWrite(dataclass)<br/>单文档事务契约"]
    DMY_plan["MysqlWritePlan.summary<br/>已验证写入计划"]
  end

  subgraph TESTS2["tests/unit ｜ 单元测试"]
    T_my["test_mysql_ingestion<br/>计划过滤+事务回滚审计"]
    T_cfg["test_config<br/>.env 回退优先级"]
  end

  subgraph EXT2["外部包与服务"]
    EXT_argparse2[("argparse<br/>ArgumentParser")]
    EXT_json2[("json<br/>loads")]
    EXT_uuid2[("uuid<br/>uuid5/uuid4")]
    EXT_datetime2[("datetime<br/>date.fromisoformat")]
    EXT_os[("os<br/>getenv / environ")]
    EXT_pymysql[("pymysql<br/>connect/execute")]
    EXT_dbserver[("MySQL 8.0<br/>urban_renewal_agent 库")]
  end

  MCLI_main --> MCLI_parser
  MCLI_parser -->|"ArgumentParser / add_parser"| EXT_argparse2
  MCLI_main -->|"build_write_plan(manifest_path=,<br/>documents_path=, chunks_path=)"| APMY_build
  MCLI_main -->|"AppSettings.from_environment()"| C_fromenv
  MCLI_main -->|"MysqlIngestionRepository(settings.mysql)<br/>.write_plan(plan)"| IREPO_writeplan

  C_fromenv --> C_dotenv
  C_fromenv -->|"getenv('MYSQL_HOST', '127.0.0.1')"| EXT_os
  C_missing --> C_fromenv
  C_dotenv -->|"path.read_text(encoding='utf-8')"| EXT_os

  APMY_build --> APMY_load
  APMY_build --> APMY_read
  APMY_build --> APMY_bdoc
  APMY_build --> DMY_plan
  APMY_load --> APMY_read
  APMY_bdoc --> APMY_sections
  APMY_bdoc --> APMY_heading
  APMY_bdoc --> APMY_city
  APMY_bdoc --> APMY_sid
  APMY_bdoc --> APMY_required
  APMY_bdoc --> APMY_optional
  APMY_bdoc --> DMY_doc
  APMY_sections --> DMY_sec
  APMY_bdoc --> DMY_chunk
  APMY_read -->|"json.loads(line)"| EXT_json2
  APMY_sid -->|"uuid5(NAMESPACE_URL, ...)"| EXT_uuid2
  APMY_bdoc -->|"uuid4() 生成 run_id"| EXT_uuid2
  APMY_optional -->|"date.fromisoformat(text)"| EXT_datetime2

  IREPO_writeplan --> IREPO_connect
  IREPO_writeplan --> IREPO_wdoc
  IREPO_writeplan --> DMY_plan
  IREPO_connect -->|"pymysql.connect(host=, port=, database=,<br/>user=, password=, charset='utf8mb4',<br/>autocommit=False)"| EXT_pymysql
  IREPO_wdoc --> IREPO_startrun
  IREPO_wdoc --> IREPO_upsertdoc
  IREPO_wdoc --> IREPO_upsertver
  IREPO_wdoc --> IREPO_upsertsec
  IREPO_wdoc --> IREPO_upsertchunk
  IREPO_wdoc --> IREPO_finish
  IREPO_wdoc -->|"cursor.execute(INSERT/UPDATE ...<br/>ON DUPLICATE KEY UPDATE)<br/>begin()/commit()/rollback()"| EXT_pymysql
  IREPO_wdoc -.异常路径.-> IREPO_failure
  EXT_pymysql -->|"写入 documents / versions /<br/>sections / chunks / runs"| EXT_dbserver

  T_my -.覆盖.-> APMY_build
  T_my -.覆盖.-> IREPO_writeplan
  T_cfg -.覆盖.-> C_dotenv
```

---

## 图 3a · 检索策略与缓存（函数级）

```mermaid
flowchart TB
  subgraph DMODELS["domain/models.py ｜ 检索领域模型"]
    D_QueryKind["QueryKind(Enum)<br/>基础概念/具体文档"]
    D_RetrievalMode["RetrievalMode(Enum)<br/>知识卡/仅关键词/混合"]
    D_Ranked["RankedCandidate(dataclass)<br/>单通道候选"]
    D_Fused["FusedCandidate(dataclass)<br/>RRF 融合候选"]
  end

  subgraph APRET["application/retrieval_policy.py ｜ 检索策略纯逻辑"]
    APRET_mode["select_retrieval_mode()<br/>基础问题走知识卡；文档问题按向量库降级"]
    APRET_rrf["reciprocal_rank_fusion()<br/>RRF 融合多通道排序（常数 60）"]
  end

  subgraph IREDIS["infrastructure/redis_cache.py ｜ Redis 缓存适配"]
    IREDIS_proto["RedisClient(Protocol)<br/>get / setex 协议"]
    IREDIS_init["QueryCache.__init__()<br/>prefix/TTL 校验"]
    IREDIS_get["get(request)<br/>按指纹读缓存"]
    IREDIS_set["set(request, response)<br/>序列化写缓存"]
    IREDIS_key["_key(request)<br/>sha256 请求指纹"]
  end

  subgraph TESTS3["tests/unit ｜ 单元测试"]
    T_ret["test_retrieval_policy<br/>模式选择/RRF 拒绝非法 rank"]
  end

  subgraph EXT3["外部包与服务"]
    EXT_hashlib3[("hashlib<br/>sha256()")]
    EXT_json3[("json<br/>loads/dumps")]
    EXT_redis[("redis<br/>setex/get")]
    SVC_redis[("Redis 服务<br/>派生答案缓存")]
  end

  APRET_mode --> D_QueryKind
  APRET_mode --> D_RetrievalMode
  APRET_rrf --> D_Ranked
  APRET_rrf --> D_Fused

  IREDIS_init --> IREDIS_proto
  IREDIS_get --> IREDIS_key
  IREDIS_set --> IREDIS_key
  IREDIS_get -->|"client.get(key)<br/>json.loads(raw)"| EXT_redis
  IREDIS_set -->|"client.setex(key,<br/>ttl_seconds, payload)"| EXT_redis
  IREDIS_key -->|"hashlib.sha256(...).hexdigest()"| EXT_hashlib3
  EXT_redis --> SVC_redis

  T_ret -.覆盖.-> APRET_mode
  T_ret -.覆盖.-> APRET_rrf
```

---

## 图 3b · API 与资源初始化（函数级）

```mermaid
flowchart TB
  subgraph API["api/main.py ｜ FastAPI 入口"]
    API_app["app = FastAPI(title=, version=)<br/>应用实例（RAG 路由后续追加）"]
    API_health["health()<br/>@app.get('/health') 健康检查"]
  end

  subgraph SCRIPT["scripts/init_resources.py ｜ 资源初始化脚本"]
    SCRIPT_main["main()<br/>check / create 分派"]
    SCRIPT_id["ensure_identifier()<br/>SQL/Milvus 标识符校验"]
    SCRIPT_mysql["create_mysql_database()<br/>CREATE DATABASE utf8mb4"]
    SCRIPT_milvus["create_milvus_database()<br/>创建 Milvus 库"]
  end

  subgraph CFG3["config.py ｜ 运行时配置"]
    CFG3_fromenv["from_environment()<br/>getenv 读取配置"]
    CFG3_missing["missing_resource_setup_values()<br/>缺失配置检查"]
  end

  subgraph TESTS3B["tests/unit ｜ 单元测试"]
    T_api["test_api_health<br/>TestClient GET /health"]
  end

  subgraph EXT3B["外部包与服务"]
    EXT_fastapi[("fastapi<br/>FastAPI / TestClient")]
    EXT_pymysql3[("pymysql<br/>connect/execute")]
    EXT_milvus[("pymilvus<br/>connections / db")]
    EXT_re3[("re<br/>fullmatch()")]
    EXT_os3[("os<br/>getenv")]
    SVC_mysql[("MySQL 服务<br/>事实源")]
    SVC_milvus[("Milvus 服务<br/>语义召回（后续阶段）")]
  end

  API_app -->|"FastAPI(title=, version=)"| EXT_fastapi
  API_app --> API_health
  API_health -->|"@app.get('/health')"| EXT_fastapi

  SCRIPT_main -->|"AppSettings.from_environment()"| CFG3_fromenv
  SCRIPT_main --> SCRIPT_id
  SCRIPT_main --> SCRIPT_mysql
  SCRIPT_main --> SCRIPT_milvus
  SCRIPT_id -->|"IDENTIFIER.fullmatch(value)"| EXT_re3
  SCRIPT_mysql -->|"pymysql.connect(host=, port=, user=,<br/>password=, charset='utf8mb4',<br/>autocommit=True)<br/>execute('CREATE DATABASE ...')"| EXT_pymysql3
  SCRIPT_milvus -->|"connections.connect(alias='resource_setup', uri=)"| EXT_milvus
  SCRIPT_milvus -->|"db.create_database(database_name=, using=)"| EXT_milvus
  EXT_pymysql3 --> SVC_mysql
  EXT_milvus --> SVC_milvus

  CFG3_fromenv -->|"getenv('MYSQL_HOST', '127.0.0.1')"| EXT_os3
  CFG3_missing --> CFG3_fromenv

  T_api -.覆盖.-> API_health
  T_api -.->|"TestClient(app)"| EXT_fastapi
```

---

## 关键外部包调用清单

| # | 所在文件 | 调用点 | 包调用（含参数） | 作用 |
|---|---|---|---|---|
| 1 | `infrastructure/mysql_ingestion_repository.py` | `_connect()` | `pymysql.connect(host=, port=, database=, user=, password=, charset="utf8mb4", autocommit=False)` | 建立 MySQL 事务连接 |
| 2 | 同上 | `_upsert_document/_version/_section/_chunk` | `cursor.execute("INSERT INTO ... VALUES (%s,...) ON DUPLICATE KEY UPDATE ...")` | 4 张表幂等写入 |
| 3 | 同上 | `_finish_run` | `cursor.execute("UPDATE ingestion_runs SET status=%s, finished_at=%s ...")` | 记录成功入库 |
| 4 | `scripts/init_resources.py` | `create_mysql_database()` | `pymysql.connect(..., autocommit=True)` + `execute("CREATE DATABASE IF NOT EXISTS ... CHARACTER SET utf8mb4")` | 初始化隔离数据库 |
| 5 | 同上 | `create_milvus_database()` | `connections.connect(alias="resource_setup", uri=)` / `db.list_database(using=)` / `db.create_database(database_name=, using=)` | 初始化 Milvus 库 |
| 6 | `infrastructure/document_parsers.py` | `_parse_pdf()` | `PdfReader(str(path))` / `page.extract_text()` | PDF 逐页文本提取 |
| 7 | 同上 | `_parse_docx()` | `Document(str(path))` / `document.paragraphs` / `document.tables` | Word 段落+表格提取 |
| 8 | 同上 | `_parse_pptx()` | `Presentation(str(path))` / `slide.shapes` | PPT 形状文本提取 |
| 9 | 同上 | `_validate_office_package()` | `ZipFile(path)` / `package.namelist()` | OpenXML 包结构校验 |
| 10 | `application/document_ingestion.py` | `_file_hash()` | `sha256()` + `path.open("rb")` 分块 `digest.update(block)` | 文件哈希（审核一致性依据） |
| 11 | 同上 / `application/mysql_ingestion.py` | `_stable_id()` | `uuid5(NAMESPACE_URL, f"urban-renewal-agent:{kind}:{value}")` | 可复现稳定 ID |
| 12 | `infrastructure/redis_cache.py` | `QueryCache.set()` | `client.setex(key, ttl_seconds, payload)` | 派生答案缓存（TTL 6 小时） |
| 13 | 同上 | `QueryCache._key()` | `hashlib.sha256(...).hexdigest()` | 请求指纹键 |
| 14 | `api/main.py` | `app` / `health` | `FastAPI(title=, version=)` / `@app.get("/health")` | API 入口 |
| 15 | `config.py` | `from_environment()` | `getenv("MYSQL_HOST", "127.0.0.1")`、`int(getenv("MYSQL_PORT", "3306"))` 等 | 环境变量配置（.env 兜底） |
| 16 | `infrastructure/legal_structure.py` | `extract_legal_clauses()` | `_CHAPTER.match(line)` / `_SECTION.match(line)` / `_ARTICLE.match(line)`（`re.compile` 预编译） | 行首条文标签识别 |
| 17 | `application/retrieval_policy.py` | `reciprocal_rank_fusion()` | `sorted(fused, key=lambda item: (-item.score, item.identifier))` | RRF 分数融合排序 |

---

## 完整调用链（文字版）

### 入库链（阶段 3，已实现）

1. `python -m urban_renewal_agent.ingestion.cli ingest` → `cli.main()`
2. → `DocumentIngestionService.ingest(input_dir=, options=)`
3. → `_discover_files` 发现支持后缀的文件 → 对每份 `_ingest_one`
4. → `_file_hash`（sha256）→ `_stable_id`（uuid5）→ `_classify_layer`（研究/政策分层）
5. → `document_parsers.mime_type_for` + `parse_document`：txt→多编码解码；pdf→pypdf；docx→python-docx；pptx→python-pptx；Office 包先过 ZipFile 校验
6. → `structured_sections.structure_sections` → `legal_structure.extract_legal_clauses`（行首 第X章/节/条 正则，拆出 `LegalClause`）
7. → `_make_chunks` → `split_text`（滑动窗口 + `_preferred_break` 找句号/换行边界）→ `ChunkRecord`
8. → `ingestion_output.write_ingestion_result(result=, output_root=)` 落盘 documents.jsonl / chunks.jsonl / report.json
9. 人工审核（`data/manifests/user-corpus-metadata-review.jsonl`）
10. `python -m urban_renewal_agent.ingestion.mysql_cli write --confirm-write` → `mysql_cli.main()`
11. → `build_write_plan(manifest_path=, documents_path=, chunks_path=)`：只取 approved+policy_compliance，校验文件哈希与块哈希，组装 `MysqlWritePlan`
12. → `AppSettings.from_environment()` 读配置 → `MysqlIngestionRepository(settings.mysql).write_plan(plan)`
13. → `pymysql.connect(..., autocommit=False)` → 每文档一个事务：`begin` → 5 步 `ON DUPLICATE KEY UPDATE` 写入 → `commit`；失败则 `rollback` + `_record_failure` 审计。

### 检索链（阶段 4，已完成）

1. 用户问题进入 `GET /answer` 或评测运行器。
2. MySQL 精确检索识别文件线索、文号/标准号、条款标签和主题词；单独条款号存在多文件歧义时要求补充信息。
3. MySQL 候选与 Milvus BGE 语义候选经 `reciprocal_rank_fusion(ranked_lists, constant=60)` 融合；每个语义命中都要用 `chunk_id` 回查 MySQL。
4. 系统输出带原文、来源 URL、版本、适用范围、核验日期与定位信息的 `EvidenceCard`。
5. 模型仅输出 `claims[].text + citation_ids[]`；程序验证每个 ID 属于本次依据卡，才渲染引用。无依据、歧义或非法引用时拒答，不展示模型原文。

### 已实现 ↔ 待实现边界

- ✅ 已实现：资料审核、解析与结构化切分、MySQL 幂等入库、精确检索、Milvus BGE 语义召回、RRF 混合检索、MySQL 依据回查、结构化引用校验、受约束问答、API 路由与 6 题真实评测。
- ⏸️ 当前按用户要求停止：Web Demo、论文策略层、PPT 生成与 GIS。后续仅进行现有代码理解和讲解。