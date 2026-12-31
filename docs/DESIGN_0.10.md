# qMemory 0.10 · 投研/学习证据层（窄门）

| 项 | 值 |
|---|---|
| 状态 | IN PROGRESS · 0.10.1 证据层 + R12 修复已落地 |
| 方向 | 证据 → 判断 → 复核 → 结果；不做通用平台和自动交易 |
| 日期 | 2027-01-01 |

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
  - `node_key` 必须是已存在的节点；来源必须存在。

**幂等键（0.10.1 / QM-78）**

- source：有 URL 用 `URL`；无 URL 用 `title|publisher|published_at`。同键再次写入保留 id，
  只更新显式给出的可变字段（kind/publisher/grade/tags/content 等）；省略的字段保留旧值。
- evidence：`node_key|source_id|stance|quote`。同键再次写入保留 id，`locator/weight/note`
  只有显式给出才更新；换 locator 或只改 weight 不再新增/静默忽略。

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
- source 的 id 以 URL（或 title/publisher/published_at）为自然键；evidence 以
  node/source/stance/quote 为自然键；补录时省略的可变字段不会清空旧值；
- evidence 可用 `source_id`、`source_url` 或 `source_title` 定位来源；
- 错误按行收集，不中断整批；
- **不自动建判断、不改 verdict**。

## 5. 非目标（留到后续）

- 还没有 documents/chunks/embeddings 文档仓库；
- 还没有自动线索（lead）生成与评分；
- 还没有持仓/收益/post-mortem 表；
- 还没有来源可靠性审计规则；
- 还没有 DSH 工具用于写 sources/evidence（本轮可用 CLI/ingest，get/report 已能读）。

## 6. 0.10.1 R12 修复

- **QM-76**：`reopen` 不带 `--assert` 时，该节点所有 `status='false'` 断言回 `pending`，
  `judged_at` 清空；既有 review 历史不动。带 `--assert` 的行为不变。
- **QM-77**：`delete` 落库的 `archive_reason` 默认 `deleted`，带原因时为 `deleted: <reason>`；
  `archive` 的 reason 保持原样，两者可区分。`restore` 仍清空归档/删除留痕。
- **QM-78**：source/evidence 自然键 + 可变字段部分 upsert（见上）。
- **QM-79**：`export --dir memory` 在节点 md 增加 `## 证据` 段，并写
  `sources.jsonl` / `evidence.jsonl`；`import --dir memory` 先回灌节点，再按旧 id 映射
  恢复 sources/evidence。旧导出没有 sidecar 时行为不变。
