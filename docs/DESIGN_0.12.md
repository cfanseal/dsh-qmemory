# qMemory 0.12 · 结果闭环、成本与生态

| 项 | 值 |
|---|---|
| 状态 | 0.12.1 落地（星图交互修复） |
| 日期 | 2027-01-01 |
| 前置 | 0.11 单机多项目 + 星云管理台 |

## 1. 要补的缺口

0.11 已经有「来源 → 证据 → 判断 → 复核」，但投研判断台账还缺最后一段：
**判断之后的结果、收益和复盘**。同时真实大库暴露两个成本问题：

- 1522 节点检索每次重新分词，重复查询约 0.5–0.6s；
- 管理台星图对全部节点做 O(n²) 力导向，大库容易卡。

## 2. schema v6：outcomes

新增 `outcomes` 表：

- `node_key` / `horizon` / `evaluated_at`：天然幂等键；
- `outcome ∈ {hit, miss, partial, neutral}`；
- `return_pct` / `benchmark_return_pct` / `alpha_pct` / `max_drawdown_pct`；
- `catalyst_hit`（true/false/未记录）；
- `note` / `source_id` / `created_at`。

`alpha_pct` 缺省且 return/benchmark 都有值时自动算差。节点必须存在；source 可选；
同一 node/horizon/evaluated_at 再次写入更新而不是新增。

## 3. 指标

新增 4 个指标，总量 16：

- `evidence_coverage`：active/settled judgment 中有 evidence 的比例；
- `outcome_coverage`：有 outcome 的比例；
- `outcome_hit_rate`：hit / 全部评估；
- `outcome_avg_alpha`：非空 alpha 的平均值。

## 4. 入口

- CLI：`qmemory outcome add KEY --outcome hit --horizon 1Y ...`、`outcome list`
- SDK：`QMemory.outcome_add()` / `outcomes()`
- 本地 HTTP：`GET /api/outcomes`、`POST /api/outcome/add`
- 本地 HTTP SDK：`QMemoryClient`（token 自动发现；支持 project/domain）
- 管理台：**结果复盘** 页、节点抽屉结果段、总览 **投研台账体检**。

![0.12 结果复盘页](screenshots/console-outcomes-0.12.png)

## 5. 成本与 UI

- `recall.text_scores` 的字段分词用进程内 LRU 缓存；真实 1522 节点重复查询从约
  0.5–0.6s 降到约 0.17–0.19s（同一进程；CLI 冷启动仍需首轮分词）。
- 管理台星图新增节点上限（默认 400，可切 800/全部）；只取亮度 Top N 并裁边；
  记忆库/API 仍可看到全部节点。
- 大库默认图规模可调，避免浏览器卡死；小库不受影响。

### 0.12.1 星图交互修复

- 点空白、按 Esc、或“清除高亮”按钮都会清除 `G.sel`；
- 力导向循环补回 `fx/fy` 固定分支：拖拽时节点贴住光标，连线随之拉长，释放后再回到模拟。

## 6. 非目标

- 不做 CRDT/多机自动合并；sync 仍是历史/实验能力；
- 不自动判定收益，不接交易/行情源；`outcome` 由人或外部流程填写；
- 不自动生成 lead 或自动改 verdict；
- 不把 Markdown 作为主管理界面；结果只在 DB/bundle 中。
