# qMemory 0.10 · 投研/学习证据层（窄门）

| 项 | 值 |
|---|---|
| 状态 | IN PROGRESS · 0.10.0 首块已落地 |
| 方向 | 证据 → 判断 → 复核 → 结果；不做通用平台和自动交易 |
| 日期 | 2026-12-31 |

## 1. 为什么是窄门

投研和学习的共同点不是“数据多”，而是：

1. 先有**来源**（公告、研报、新闻、书、论文、笔记）；
2. 再把原文中的**证据**绑定到判断/假设；
3. 判断可以复核、证伪、修订、传播；
4. 最后用结果/复盘产生经验。

因此 0.10 不把原始文档直接变成 nodes，也不自动生成投资建议；它为“证据—判断”增加一层可追溯的锚点，供投研和学习共用。

## 2. schema v5

新增两张表：

- `sources`：id, fp, kind, title, publisher, url, published_at, ingested_at, grade, tags, content,
  created_at, updated_at。
  - `kind ∈ {filing, news, report, book, paper, note, dataset, other}`
  - `grade ∈ {A, B, C, D}`：A 公告/原始数据 > B 研报/权威 > C 媒体 > D 传闻
- `evidence`：id, fp, node_key, source_id, stance, quote, locator, weight, note, created_at。
  - `stance ∈ {supports, contradicts, context}`
  - `node_key` 必须是已存在的节点；来源必须存在；fp 去重。

旧库打开时先备份，再通过 `CREATE TABLE IF NOT EXISTS` 迁移到 v5。

## 3. CLI

```bash
qmemory source add --title "2025 年报" --kind filing --grade A \
  --publisher "公司公告" --url https://... --published-at 2025-03-31 --content "..."
qmemory source list [--kind filing] [--grade A] [--json]

qmemory evidence add KEY --source 1 --stance supports --quote "原文关键句" \
  --locator "p.12" --weight 0.8
qmemory evidence list [--node KEY] [--source 1] [--json]

qmemory ingest records.jsonl          # sources + evidence 批量 JSONL
qmemory get KEY --full --json         # 含 evidence/sources
qmemory report --key KEY --format md  # 含来源/证据全文
```

## 4. JSONL 摄取

每行一个对象，`type` 缺省时：

- 有 `title` → `source`
- 否则 → `evidence`

```json
{"type":"source","title":"2025 年报","kind":"filing","grade":"A","url":"https://...","content":"..."}
{"type":"evidence","node":"thesis.key","source_url":"https://...","stance":"supports","quote":"...","locator":"p.3"}
```

- 来源/证据均幂等；
- evidence 可用 `source_id`、`source_url` 或 `source_title` 定位来源；
- 错误按行收集，不中断整批；
- **不自动建判断、不改 verdict**。

## 5. 非目标（留到后续）

- 还没有 documents/chunks/embeddings 文档仓库；
- 还没有自动线索（lead）生成与评分；
- 还没有持仓/收益/post-mortem 表；
- 还没有来源可靠性审计规则；
- 还没有 DSH 工具用于写 sources/evidence（本轮可用 CLI/ingest，get/report 已能读）。
