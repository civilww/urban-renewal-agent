# Spec 0003：本地文档入库管线

**状态：已确认**  
**优先级：P0**  
**依赖：Spec 0001、0002**

## 1. 目标

将本地资料解析为可追溯的标准化中间产物；在连接 MySQL、Redis、Milvus 前，先完成可重复、可检查的“发现—解析—切分—清单导出”闭环。

## 2. 输入边界

- 默认输入目录：`data/raw/private-or-user/`。
- 支持：`.txt`、`.md`、`.pdf`、`.docx`、`.pptx`。
- `.doc`、`.ppt` 必须先由用户转换；未知格式或伪装文件应被拒绝。
- 原始文件只读，管线不得移动、覆盖或重命名它们。

## 3. 输出边界

- 每次运行在 `data/processed/<run-id>/` 生成：
  - `documents.jsonl`：文件、哈希、MIME、解析状态与基础元数据建议；
  - `chunks.jsonl`：文本块、位置、字符区间与来源文件；
  - `report.json`：运行汇总和逐文件错误。
- 不连接外部服务时，输出可作为 MySQL/Milvus 写入的可审查草稿，不声称已入库。

## 4. 处理规则

1. 根据文件扩展名和文件签名双重校验格式。
2. PDF 按页提取文字；无可提取文本时记录 `no_extractable_text`，不做静默 OCR。
3. 使用段落边界优先、固定字符长度兜底的中文切分；块保留页码/文本位置。
4. 每个块均含源文件 SHA-256 与稳定的确定性 ID。
5. 依据文件名只生成**待人工确认**的标题/资料层级建议；不臆造发布机关、文号、日期、有效状态或来源链接。
6. 论文标为 `research_paper`，其块默认不进入政策合规检索范围。
7. 单文件解析失败不阻断其他文件；报告必须给出失败原因。

## 5. 命令接口

```powershell
python -m urban_renewal_agent.ingestion.cli ingest \
  --input-dir data/raw/private-or-user \
  --output-dir data/processed
```

可选参数：`--chunk-size`、`--chunk-overlap`、`--include-research`。

## 6. 验收标准

1. 当前有效的 8 份资料都获得文档记录；错误页 PDF 被明确拒绝。
2. `txt` 文件、可提取 PDF 至少生成一个带来源位置的块。
3. 输出不含原始文件全文副本以外的无来源结论；每条块可映射至一个原始文件及页码（PDF）或字符位置（文本）。
4. 相同输入和参数重复运行时，文档/块 ID 与哈希一致。
5. 单元测试覆盖：格式识别、伪 PDF 拒绝、确定性切分、论文分层。

## 7. 后续集成

- MySQL writer：读取 `documents.jsonl` 和 `chunks.jsonl`，映射至 `documents`、`document_versions`、`document_sections`、`document_chunks`。
- Milvus writer：在 Embedding 模型与维度通过 ADR 确认后，读取相同的块清单写入向量集合。
