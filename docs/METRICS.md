# dsh-qMemory 量化口径（METRICS）

> 原则：**一个数字只有一处算得出来**；每个指标在代码里带 `formula` 字段（`qmemory/core/score.py → METRICS`），
> `qmemory stat` 打印时把公式一起打出来。`qmemory audit` 的 `missing-formula` 规则守着「指标不许没有口径」。

---

## 1. 十六个指标

| 指标（键） | 公式 | 分母为 0 时 |
|---|---|---|
| 召回@k（`recall_at_k`） | expect key 出现在 top-k 的题数 / golden 总题数 —— 由 `qmemory bench` 计算 | 基准题数 |
| 采用率（`adoption_rate`） | `hits>0` 的 judgment 节点数 / 全部 judgment 节点数 | `None`（不是 0） |
| 采用准确率（`use_precision`） | `accepted` 采用次数 / (`accepted` + `rejected` 采用次数) | `None` |
| 过期未复员率（`stale_rate`） | `as_of` 早于 TTL 且 `verdict=pending` 的活跃节点数 / 带 `as_of` 的活跃节点数 | `None` |
| 边密度（`edge_density`） | `edges / nodes`；同时给有效边占比 = `weight>0` 的边 / 全部边 | `None` |
| 涌现候选转化率（`emergence_conversion`） | `accepted` 候选 / (`accepted` + `dismissed` 候选) | `None` |
| 任务成功率（`jobs_success_rate`） | `jobs/runs.jsonl` 中 `status==ok` 的 run 数 / 全部 run 数 | `None`（0 个 run） |
| 证伪条件覆盖率（`falsifier_coverage`） | active/settled judgment 中 `falsified_by` 与 `as_of` 都非空的数量 / active/settled judgment 数 | `None` |
| 按期复核率（`review_on_time_rate`） | `status∈{true,false}` 且 `due` 非空的断言中，`judged_at[:10] <= 原始 asserts.due` 的比例；void 不计 | `None` |
| 未收口影响数（`open_impact_count`） | `impacts.status='open'` 的行数（整数，越低越好） | 0 |
| 待复核队列数（`overdue_review_count`） | `review_queue(today).total` = open impacts + 到期断言 + stale 节点 + 孤儿断言（整数） | 0 |
| 置信度 Brier（`confidence_brier`） | 当前 supported/falsified 节点取最近一条带 `confidence_after` 的 supported/falsified review：`mean((confidence_after - outcome)^2)`，outcome=supported 1 / falsified 0；还有 ECE = 分桶加权置信度-支持率差 | `None`（无样本） |
| 证据覆盖率（`evidence_coverage`） | active/settled judgment 节点中至少绑定一条 evidence 的数 / active/settled judgment 节点数 | `None` |
| 结果覆盖率（`outcome_coverage`） | active/settled judgment 节点中至少有一条 outcome 的数 / active/settled judgment 节点数 | `None` |
| 结果命中率（`outcome_hit_rate`） | `outcome='hit'` 的评估数 / 全部 outcome 评估数 | `None` |
| 平均超额收益（`outcome_avg_alpha`） | `outcomes.alpha_pct` 非空值的平均值（百分点）；alpha 缺省时由 return − benchmark 回填 | `None` |

> 「活跃节点」= `stage ∈ {active, settled}`；「judgment 节点」= `kind='judgment'`（doc/事实/问题不计入采用率分母）。
> `None` 表示「分母为 0、算不出来」，与 0 区分（避免「看起来像 0%」的假数字）。

### 附带的两个比值（不进 16 项，但报告里有）

| 名称 | 公式 |
|---|---|
| 有效边占比（`valid_edge_ratio`） | `weight>0` 的边 / 全部边 |
| 亮节点占比（`bright_node_ratio`） | `brightness ≥ 0.5` 的活跃节点 / 活跃节点 |

---

## 2. 星图健康度

```
health = 0.4 × 有效边占比 + 0.3 × 亮节点占比 + 0.3 × (1 − 过期未复员率)
```

- 没有任何活跃节点时 `health = None`
- 取值范围 0..1；`qmemory stat` 会同时打印这条公式

---

## 3. 节点亮度与星等

```
brightness = 0.4 · norm(hits_eff) + 0.3 · recency + 0.2 · confidence + 0.1 · norm(degree)
```

| 分量 | 定义 | 说明 |
|---|---|---|
| `hits_eff` | `hits × 0.95^(闲置周数)` | 闲置周数 = (today − last_used)/7；**久不用每周 ×0.95** |
| `norm(hits_eff)` | `log1p(hits_eff) / log1p(全体最大 hits_eff)` | 压缩长尾 |
| `recency` | `0.5^(距 as_of 天数 / 30)` | 半衰期 30 天；无 as_of 退回 last_used / created_at |
| `confidence` | `supported 1.0 / pending 0.5 / falsified 0.1` | 由 `verdict` 决定（断言判 true/false 会回写） |
| `norm(degree)` | `degree / 全体最大 degree` | 连得越多越亮（只数 `weight>0` 的边） |

再乘 **stage 因子**：`active 1.0 / settled 0.9 / superseded 0.3 / retired 0.2`。最后截断到 `[0, 1]`。

> 0.6 的 `nodes.confidence` 是**主观置信度**（0..1，可由 `add --confidence` 或 `review --confidence-after` 写入），与上表的 verdict confidence **不是同一个字段**；它不进入亮度、检索或排序，只在 get/report/export 展示。

> 0.7 的 `confidence_brier` 使用 review 的 `confidence_after` 与最终 verdict 对齐；它不改变节点亮度，也不是外部校准结果。样例：两个节点，复核 confidence 0.8 最后 supported、0.2 最后 falsified → Brier = `(0.04+0.04)/2 = 0.04`；ECE = 各桶 0.2 加权平均 = 0.20。

**星等**：`stars = 1 + min(4, floor(brightness × 5))` → 1..5 星（5 最亮）。

`graph.explain_brightness(node, max_hits, max_degree, today)` 返回所有中间量（`hits_eff / norm_hits /
days_since_as_of / recency / confidence / norm_degree / stage_factor`）与公式字符串。

---

## 4. 边权

```
weight = rel_weight(rel) × min(strength / 5, 1) × cross_validate_count
```

| rel | kind4 | rel_weight |
|---|---|---:|
| supports / same_mechanism | semantic | 1.0 |
| same_family | semantic | 0.9 |
| migrates / applies | semantic | 0.8 |
| relates | semantic | 0.7 |
| contradicts | tension | 0.8 |
| juxtaposes | tension | 0.6 |
| asks / pending / blocked_by | pending | 0.5 |
| cooccurs / cooccur | cooccur | 0.2 |
| 未知 rel | semantic | 0.7 |

`strength` 默认 3.0（= 0.6 的强度折扣），**超过 5 封顶**；`cross_validate_count` = 交叉验证证据条数（默认 1）。

例：`supports, strength=5, cv=1 → 1.0`；`cooccurs, strength=5 → 0.2`；`supports, strength=5, cv=2 → 2.0`。

### 边方向（0.6 判断台账）

- `a --rel--> b` 表示 **a 对 b** 的关系：`supports` = a 支持 b；`applies` = a 适用于 b；`migrates` = a 迁移到 b。
- 只有 `direction='forward'` 的 supports/applies/migrates 边参与影响传播（默认 2 跳），`contradicts` 只从源节点走 1 跳；`legacy` 不自动传播。
- 新 `qmemory link` 写 `forward`；重跑 link 会把存量边更新为 `forward`。`qmemory audit` 的 `legacy-edge-direction` 列出未确认方向的语义/张力边。

### 判断台账指标样例（可复算）

有 3 个 active judgment，其中 2 个同时有 `falsified_by` + `as_of` → `falsifier_coverage = 2/3 ≈ 0.6667`。
有 2 条已判定断言，原始 due 为 1 月 10 日与 1 月 15 日；judged_at 分别为 1 月 9 日与 1 月 20 日 → `review_on_time_rate = 1/2 = 0.5`（即使中途延期过，仍按原始 due）。
当前 open impacts = 3，队列合计 = 5 → `open_impact_count = 3`，`overdue_review_count = 5`。

---

## 5. 检索融合分

```
无 embedding：score = 0.60·norm(text) + 0.25·norm(edge) + 0.15·brightness
有 embedding：score = 0.50·norm(text) + 0.20·norm(edge) + 0.15·brightness + 0.15·cosine
```

- `text`：BM25 风格词面分 —— 每个 query 词取**最强字段**权重 × `(1+ln tf)` × idf，再乘 query 词覆盖度
  （字段权重：trigger 1.8 > title 1.5 > claim 1.0 > body 0.6）
- `edge`：从词面种子沿边扩散 1 跳：`seed 分 × 边权 × alpha(0.5)`，取最大值；多跳递推
- `norm(x)`：除以本次候选里的最大值
- 结果里的 `parts` 字段给出 `text / edge / brightness / cosine` 四个分量，`via` 标明是 `text`、`edge` 还是 `embedding` 命中

---

## 6. benchmark 口径

```
recall@k = 命中 expect key 出现在 top-k 的题数 / golden 总题数
MRR      = mean(1 / 第一个命中的名次)
```

数据：`bench/corpus.jsonl`（36 条语料）、`bench/golden.jsonl`（36 题）、`bench/golden_hard.jsonl`（10 题，换说法）。
复跑：`qmemory bench`。结果写在 [`docs/BENCHMARK.md`](BENCHMARK.md) 与 `docs/BENCHMARK_hard.md`。
