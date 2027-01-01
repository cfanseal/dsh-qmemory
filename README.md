# dsh-qMemory

**会自我校验、可量化的记忆星图** —— 面向「项目内记忆管理」的本地优先记忆层：投研 · 学习 · 创意。

`qmemory` · **v1.0.0** · Python ≥ 3.11 · SQLite 单一真源 · **0 第三方依赖** · MIT · 作者 **quickstudy (Thomas Yang)**

> 🌐 项目主页：[`docs/index.html`](docs/index.html) —— GitHub Pages：<https://cfanseal.github.io/dsh-qmemory/>

| 验证 | 数值 |
|---|---|
| 单元测试 | **256 passed**（`pytest` / `python -m unittest discover -s tests`；含 JS 侧 `node --test` 17 条） |
| benchmark（36 题 / 36 条语料） | recall@1 **100%** · recall@3 **100%** · MRR **1.000** |
| benchmark hard（10 题 · 换说法） | recall@1 **90%** · recall@3 **100%** · MRR **0.950** |
| 运行时依赖 | **0**（仅 Python 标准库） |
| 数据位置 | 项目内 `.qmemory/qMemory.db`；共享层在本机 `~/.qmemory/`（不上云） |
| 开箱 Demo | `qmemory demo` → 89 个脱敏节点 / 386 条边，独立 `~/.qmemory/demo/demo.db`；[静态 Demo](https://cfanseal.github.io/dsh-qmemory/demo/) 无需安装 |
| 可选 Rust 热路径 | 1522 节点 warm `text_scores` **143ms → 34ms（4.2×）**；端到端 `recall` **190ms → 95ms（2.0×）**；默认不启用 |

> benchmark 是**自带的小型回归基准**（脚本 + 数据集都在仓库里，可复跑），不是第三方评测；
> 见 [`docs/BENCHMARK.md`](docs/BENCHMARK.md) 与 `bench/README.md`。

---

## 1. 为什么做它

多数「agent 记忆」项目在拼**管道**：多 Provider、抽象层、同步、生态。dsh-qMemory 不拼这些，
它只做三件很多项目**没有成套做**的事：

1. **知识星图（可推演）** —— 节点有亮度/星等，边有四类（语义 / 张力 / 待解 / 共现），一组连通节点 = 星座；每个数字都能点开看公式。
2. **量化评价（一切可量）** —— 16 个可复跑指标（7 个既有 + 4 个判断台账指标 + 置信度 Brier + 4 个证据/结果指标）+ 星图健康度；每个指标自带口径公式，一条 `qmemory bench` 出表。
3. **验证闭环（说得对不对）** —— 写知识必填 `falsified_by`（什么证据会证伪它）+ `as_of`（时效）；到期断言与 stale 节点进入复核队列；`review` 是 verdict 唯一入口；`falsified` 沿 forward 边生成 impact，人工收口。

**三条边界（做 / 不做）**

| | 做 | 不做 |
|---|---|---|
| 范围 | 本地优先（SQLite + 文件快照）、DSH 插件 | ❌ 云托管、多 Provider 抽象 |
| 记忆范围 | 按项目一份 DB；本机 shared/profile 显式共享 | ❌ 云端全局记忆、多机同步 |
| 用途 | 专注项目内记忆：投研 / 学习 / 创意 | ❌ 通用 agent 记忆大杂烩 |

---

## 2. 安装与快速开始

```bash
# 方式 A：不安装，直接跑
python -m qmemory --help

# 方式 B：可编辑安装（得到 qmemory 命令）
pip install -e .
qmemory --help
```

```bash
qmemory init                                              # 初始化 .qmemory/qMemory.db
qmemory add "PB 分位比绝对市净率更能刻画估值位置" \
  --key inv.pb --trigger "PB分位|估值位置" \
  --as-of 2026-12-30 --falsified-by "若 PB 分位与未来一年收益长期无关则证伪"
qmemory search "估值位置怎么看"                          # 只记 shown（展示）
qmemory use inv.pb --outcome accepted                    # 采用 → hits+1
qmemory review-queue                                      # 到期断言 / stale 节点 / open impacts
qmemory review inv.pb --decision supported --evidence "…"
qmemory stat                                             # 量化总览（每指标带口径）
qmemory serve --open                                     # 打开可视化记忆管理台（DB 直读）
qmemory ui -o ui/index.html                              # 单文件静态星图
qmemory bench                                            # 跑 benchmark
```

完整演示（含连边 / 断言 / 涌现 / 星图）：

```bash
python examples/quickstart.py
```

### 一条命令打开公开 Demo

```bash
qmemory demo                  # 加载脱敏示例库，启动本地管理台并打开浏览器
qmemory demo --prepare-only   # 只准备数据库
qmemory demo --reset          # 强制从包内 SQL 重载
qmemory demo --stop           # 停止 --detach 起的 demo 服务
```

- 不想装环境？直接打开 [静态 Demo](https://cfanseal.github.io/dsh-qmemory/demo/)：同一套 89 节点数据，无需后端；总览、星图、记忆库、复核和节点抽屉都能点，写操作只读隐藏；
- Demo 库在 `~/.qmemory/demo/demo.db`，**独立于当前项目库**，不登记到本机项目索引；
- 数据来自真实投研记忆的精选脱敏集：**89 个节点、386 条边、3 次采用、1 条待复核断言**；
- 74 条通用投研/方法条目的正文已清空，只保留标题、claim、触发词、证伪条件和边；不含实际持仓、账户、个人姓名、私有 URL 或内部提示词；
- 没有伪造 `sources` / `evidence` / `outcomes`，所以结果复盘页默认为空，相关功能入口仍在；
- 可直接查看 [demo SQL](qmemory/demo/qmemory-demo.sql) 与 [DEMO.md](docs/DEMO.md)。

Demo 的 15 条平台/模板条目保留短正文，用于展示 qMemory 自己的治理字段；74 条投研条目
来自 `E/P/M/F` 通用原则、方法和研究事实。管理台是深色星云界面：总览、星图、记忆库、
结果复盘、复核、来源证据、项目共享、系统/API 都在本地页面里。

### 0.11：单机、DB only、直接管理

```bash
qmemory init                     # 建项目库并登记到本机项目索引
qmemory projects                 # 本机项目列表
qmemory projects add ../another  # 只登记路径，不复制记忆
qmemory serve --open             # 总览 / 星图 / 记忆库 / 结果复盘 / 复核 / 来源证据 / 项目共享
qmemory promote inv.pb --to shared   # 显式共享；带来源与证据
```

```python
from qmemory import QMemory

with QMemory() as mem:          # 默认只读当前项目，不串库
    mem.add("毛利率将回升", key="thesis.gm", as_of="2026-12-20",
            falsified_by="连续两季下滑")
    mem.search("毛利率", k=5)
    mem.get("thesis.gm")
    mem.search("估值", scopes=("project", "shared"))   # 跨域必须显式
    mem.export_bundle("qmemory.bundle.json")          # DB-only 迁移
```

- 新的管理台是深色星云主题：星图、节点全貌、来源证据、复核、项目切换与共享都在网页里完成。
- **DB 唯一真源**：管理台、SDK、迁移都不依赖 Markdown；`export --dir memory` 仅是兼容视图。
- **项目隔离**：每个项目独立 SQLite；`shared` / `profile` 是本机显式共享层，`promote` 复制而不是移动。

![qMemory 1.0 静态 Demo 管理台总览](docs/screenshots/console-demo-1.0.png)

### 0.12：结果闭环、成本与生态

```bash
qmemory outcome add thesis.gm --outcome hit --horizon 1Y \
  --evaluated-at 2027-01-31 --return-pct 12.5 --benchmark-pct 5.0 \
  --max-drawdown-pct -8 --catalyst-hit true --note "复盘说明"
qmemory outcome list --node thesis.gm
```

```python
from qmemory import QMemory, QMemoryClient

with QMemory() as mem:
    mem.outcome_add("thesis.gm", outcome="hit", horizon="1Y",
                    return_pct=12.5, benchmark_return_pct=5.0)

# 连本地 qmemory serve；写请求自动带 token
client = QMemoryClient("http://127.0.0.1:8765")
client.search("估值", k=5)
client.outcome_add("thesis.gm", outcome="miss", return_pct=-3)
```

- 管理台新增 **结果复盘** 页与 **投研台账体检**：证伪条件、证据、结果覆盖率、命中率、平均 alpha。
- 真实大库：短进程检索按字段分词缓存，星图默认只载入前 400 节点并裁边，避免浏览器卡死；完整节点仍在记忆库/API。

---

## 3. 四个核心回路

```
┌─────────────────────────── 写入 ───────────────────────────┐
│  add（必填 as_of + falsified_by）→ 冲突提醒（不自动改）      │
└───────────────┬────────────────────────────────────────────┘
                ▼
    ┌───────────────────────── ┐      ┌──────────────────────────┐
    │ search  → shown+1（展示）│ ───▶ │ use → accepted（hits+1）│
    │ 词面 + 边遍历 + 亮度     │      │      rejected（+rejected）│
    └───────────────────────── ┘      └─────────────┬────────────┘
                ▲                                    ▼
       ┌────────┴────────┐                 ┌────────────────────┐
       │  revise（新 claim │                 │ review：复核队列 →     │
       │  → 新版本，旧版降权）│                 │ supported/falsified    │
       └─────────────────┘                 └────────────────────┘
                ▲                                    │
                └──── emerge（张力/待解/孤立 → 候选，人点头才成星）
```

- **展示 ≠ 采用**（继承自 DSH Brain3.8X）：`search` / `gate` 只加 `shown`；`use` 才加 `hits`（用一次 → 亮度↑）。
- **修订不删旧版**：`revise K --new-claim "…"` 生成新节点（`supersedes=K`），旧节点 `stage=superseded`（亮度 ×0.3）。
- **涌现有闸门**：张力边 / 无连接的 `question` / 亮而孤立 → 只落 `candidates`；`emerge accept|dismiss` 才算数。
- **验证闭环**：`assert add … --due` → `review-queue` → `review <key> --decision supported|falsified --evidence …`（`review` 是 verdict 唯一入口，`assert judge` 只是兼容转调）。`falsified` 不自动改下游 verdict，只生成 open impacts，人工收口；`reopen` 可把 `falsified` 退回 `pending`。

---

## 4. 星图：亮度与边权（可解释）

**节点亮度**（`graph.explain_brightness()` 能逐项拆开核对）：

```
brightness = 0.4·log1p(hits·0.95^idle_weeks)/log1p(max_hits)
           + 0.3·0.5^(days_since_as_of/30)
           + 0.2·confidence(verdict)          # supported 1.0 / pending 0.5 / falsified 0.1
           + 0.1·degree/max_degree
           × stage_factor                     # active 1.0 / settled 0.9 / superseded 0.3 / retired 0.2
```

- **用进废退**：hits 每周 ×0.95（闲置越久越暗）；新鲜度半衰期 30 天
- **星等**：亮度 → 1..5 星（`stars = 1 + floor(brightness×5)`）

**边权**：

```
weight = rel_weight(rel) × min(strength/5, 1) × cross_validate_count
```

四类边：`semantic`（语义：supports / same_mechanism / same_family / migrates / applies）、
`tension`（张力：contradicts / juxtaposes）、`pending`（待解：asks）、`cooccur`（共现：机器边，权重 0.2）。

**边方向（0.6）**：`a --rel--> b` 表示 a 对 b 的关系。`supports` = a 支持 b，`applies` = a 适用于 b，`migrates` = a 迁移到 b。影响传播只走 `direction='forward'` 的语义边（supports/applies/migrates，默认 2 跳）与 1 跳 contradicts；`direction='legacy'` 的存量边不自动传播。新 `qmemory link` 写 forward，重跑 link 即可确认存量边方向；`qmemory audit` 会列出 `legacy-edge-direction`。

**星座** = 连通分量（≥3 个 active/settled 节点；共现边不参与连通）。

**检索** = 词面（BM25 风格：`trigger 1.8 > title 1.5 > claim 1.0 > body 0.6`）
+ 边遍历（1 跳 × 边权 × 0.5）+ 亮度 + 可选 embedding（只做补充召回）：

```
无 embedding：0.60·norm(text) + 0.25·norm(edge) + 0.15·brightness
有 embedding：0.50·norm(text) + 0.20·norm(edge) + 0.15·brightness + 0.15·cosine
```

**本地 embedding provider（0.9.1）**：配置 `QMEMORY_EMBEDDER_CMD` 为一个本地命令；qMemory 把文本写 stdin，读取 stdout 的 JSON 数字数组（也接受 `{"embedding":[...]}`）。没有第三方依赖、不走 shell；`search` / MCP / gate 使用它，gate 在 provider 失败时回退词面。未配置时检索行为与之前完全一致。

---

## 5. 量化：16 个指标 + 星图健康度

`qmemory stat` 每个指标都带公式（代码里 `score.METRICS[name]["formula"]`）：

| 指标 | 口径 |
|---|---|
| 召回@k | expect key 出现在 top-k 的题数 / golden 总题数（`qmemory bench` 计算） |
| 采用率 | hits>0 的 judgment 节点数 / 全部 judgment 节点数 |
| 采用准确率 | accepted 采用次数 / (accepted + rejected 采用次数) |
| 过期未复员率 | as_of 早于 TTL 且 verdict=pending 的活跃节点数 / 带 as_of 的活跃节点数 |
| 边密度 | edges / nodes（同时给有效边占比 = weight>0 的边 / 全部边） |
| 涌现候选转化率 | accepted 候选 / (accepted + dismissed 候选) |
| 任务成功率（0.4） | `jobs/runs.jsonl` 里 status==ok 的 run 数 / 全部 run 数（0 个 run → None） |
| 证伪条件覆盖率（0.6） | active/settled judgment 中 falsified_by 与 as_of 都非空的数量 / active/settled judgment 总数 |
| 按期复核率（0.6） | status∈{true,false} 且 due 非空的断言中，`judged_at[:10] <= 原始 asserts.due` 的比例；void 不计 |
| 未收口影响数（0.6） | `impacts.status='open'` 的行数（整数，越低越好） |
| 待复核队列数（0.6） | `review_queue(today).total` = open impacts + 到期断言 + stale 节点 + 孤儿断言（整数） |
| 置信度 Brier（0.7） | 当前 supported/falsified 节点取最近一条带 `confidence_after` 的复核：`mean((confidence_after-outcome)^2)`；无样本→None；越低越好 |

**星图健康度** = `0.4×有效边占比 + 0.3×亮节点占比(brightness≥0.5) + 0.3×(1−过期未复员率)`

详见 [`docs/METRICS.md`](docs/METRICS.md)。

---

## 6. 存储模型（SQLite 一张库）

| 表 | 作用 | 关键列 |
|---|---|---|
| `nodes` | 知识节点 | key / kind / claim / body / trigger / stage / as_of / falsified_by / verdict / confidence / archived_at / archive_reason / hits / shown / rejected / brightness / stars / supersedes / superseded_by |
| `edges` | 边 | a / b / rel / kind4 / direction(forward\|legacy) / strength / weight / cross_validate / evidence |
| `uses` | 采用明细 | key / used_at / outcome(accepted\|rejected) / right / judged_at |
| `asserts` | 到期断言 | group_name / text / key / migrated_from / due（复核永远不改写）/ status(pending\|true\|false\|void) / note |
| `candidates` | 涌现候选 | fp / kind(tension\|question\|isolated) / payload / status(open\|accepted\|dismissed) |
| `findings` | 审计发现 | fid / rule / level / detail / status(open\|fixed\|waived) |
| `reviews` | 复核记录（不可变） | key / assert_id / decision / evidence / note / actor / requested_by / previous_verdict / next_verdict / due_after / confidence_after / request_id UNIQUE / created_at |
| `impacts` | 影响传播 | source_key / target_key / reason / source_ref / depth / path / status(open\|reviewed\|ignored) / fp（open 部分唯一） |
| `sources` | 来源（0.10） | fp UNIQUE（URL 或 title/publisher/published_at 自然键）/ kind / title / publisher / url / published_at / ingested_at / grade(A-D) / tags / content |
| `evidence` | 证据绑定（0.10） | fp UNIQUE（node/source/stance/quote 自然键）/ node_key / source_id / stance(supports\|contradicts\|context) / quote / locator / weight / note |
| `meta` | 元信息 | schema_version / created_at |

**知识库纯 DB**：`memory/` 目录是 `qmemory export` 出来的兼容观察视图（每节点一个 `.md` + `INDEX.md` + `_star_map.json`，
0.10.1 起另含 `sources.jsonl` / `evidence.jsonl` sidecar；节点 md 有 `## 证据` 段），
可用 `qmemory import` 回灌（只回灌知识字段与来源/证据，不回灌 hits/shown 这类运行账）。
0.11 的单机管理请直接用 `qmemory serve`；迁移用 `qmemory bundle`，不需要 Markdown。

---

## 7. CLI 速查

```
qmemory init                                          初始化项目记忆库
qmemory projects [list|add PATH]                       本机项目索引（只登记，不复制）
qmemory promote <key> --to shared|profile              显式共享节点 + 来源/证据
qmemory serve --open                                   可视化记忆管理台（DB 直读）
qmemory add "claim" --trigger "…" --as-of … --falsified-by "…"
qmemory get <key> [--json]
qmemory get <key> --full --json                       节点 + 边/断言/复核/影响
qmemory search "<query>" [-k 6] [--all] [--json]
qmemory use <key> --outcome accepted|rejected [--right true|false]
qmemory judge <use_id> right|wrong
qmemory link A B --rel supports [--kind4 …] [--strength 3] [--evidence "…"]
qmemory source add --title "2025 年报" --kind filing --grade A --url https://… --content "…"
qmemory source list [--kind filing] [--grade A] [--json]
qmemory evidence add KEY --source ID --stance supports --quote "原文" [--locator p.3]
qmemory evidence list [--node KEY] [--source ID] [--json]
qmemory ingest records.jsonl                         批量 sources/evidence JSONL
qmemory outcome add KEY --outcome hit|miss|partial|neutral --horizon 1Y --return-pct 12.5 --benchmark-pct 5
qmemory outcome list [--node KEY] [--json]            投研结果 / 复盘记录
qmemory edges [--key K]
qmemory revise <key> --note "…" | --new-claim "…"
qmemory revise <key> --new-claim "…" [--new-proposition]
qmemory assert add "…" --due YYYY-MM-DD [--key K]
qmemory assert list [--due] ｜ assert judge <id> true|false
qmemory verify [--today …] [--ttl-days 90]
qmemory review <key> --decision supported|falsified|inconclusive|void|deferred|reopen \
  [--evidence "…"] [--assert ID] [--due-after YYYY-MM-DD] [--note "…"] [--json]
qmemory review-queue [--today …] [--json]              到期断言 / stale / open impacts / 孤儿断言
qmemory impact list [--open|--all] [--json]
qmemory impact resolve <id> --status reviewed|ignored [--note "…"]
qmemory report [--key K] [--scope S] [--since …] [--until …] [--as-of …] [--format md|json] [--redact]
qmemory calibration [--json]                           置信度校准（Brier / ECE / 分桶）
qmemory archive <key> [--reason "…"]                   归档（stage=retired；不再默认检索）
qmemory restore <key>                                 恢复归档节点
qmemory delete <key> [--reason "…"]                    软删除（留痕、可 restore；reason 落库带 deleted: 标记）
qmemory refresh                                       重算亮度/边权/星等
qmemory emerge [scan] ｜ emerge accept <id> ｜ emerge dismiss <id>
qmemory stat [--json]                                 量化总览（每指标带口径）
qmemory audit [run|list|waive <fid>]                  审计台
qmemory export --dir memory ｜ import --dir memory     兼容：Markdown 视图（管理/迁移请用 serve/bundle）
qmemory ui -o ui/index.html                           静态星图
qmemory ledger -o ledger/index.html                   完整判断台账页（离线 HTML）
qmemory mcp [--allow-write]                           MCP stdio 服务（默认只读）
qmemory bundle export --out qmemory-bundle.json       可移植备份/迁移（JSON + SHA-256）
qmemory bundle import --in qmemory-bundle.json [--merge]
qmemory sync serve [--host 127.0.0.1] [--port 8790] [--token …]   # 历史/实验，0.11 不做多机
qmemory trail verify [--json] ｜ trail tail [-n 20]
qmemory sync push https://host --name proj --token …  ｜ sync pull … [--merge] ｜ sync status …
qmemory bench [--golden …] [--out docs/BENCHMARK.md]
qmemory gate "<本轮问题>" --cwd <会话目录> [--json] ｜ qmemory brief [--json]   （DSH 插件用；--cwd 按项目路由）
qmemory domains                                        四层域：project / shared / profile / harness
qmemory migrate-scope [--move]                         0.2→0.3：default→project（--move 搬 shared/profile 行）
qmemory last [--json]                                  回合记忆栏：上一轮 gate 注入了什么
qmemory job add "巡检" --when "daily 08:30" --do verify 定时任务（0.4；session/event 触发，无 daemon）
qmemory job list | tick [--dry] | log [--job ID] | pause <id> | resume <id>
qmemory job fanout "<任务>" --targets 3                派蜂请求落盘 .qmemory/jobs/fanout/
qmemory serve [--port 8765] [--read-only]              本地管理台（0.11 深色星云管理台；仅 127.0.0.1 + token）
```

**多域（0.3）**：`profile`（`~/.qmemory/profile.db`，个人）· `shared`（`~/.qmemory/shared.db`，团队）·
`project`（`<repo>/.qmemory/qMemory.db`）· `harness`（`~/.qmemory/harness/<id>.db`，由 `QMEMORY_HARNESS` 显式给才读）。
**本机项目索引（0.11）**：`~/.qmemory/projects.db` 只记项目路径/标题；`qmemory projects` 查看，`qmemory serve` 可在空间下拉里切换。
gate 各域各自 recall → 加权 RRF（`Σ w/(60+rank)`，w=project 1.0 / harness 0.9 / shared 0.6 / profile 0.4）→ 逐行装进 900 字。
`<repo>/.qmemory/scope.json` 可关层；`QMEMORY_HOME` 可换用户级目录。

全局参数 `--db <path>` 可放在子命令前或后；默认 `.qmemory/qMemory.db`（或环境变量 `QMEMORY_DB`；0.1 的旧库 `qmemory.db` 会自动迁移改名）。

---

## 8. DSH 插件（宿主 + 客户端薄壳）

`qmemory/plugin/` 是 DSH 插件（随包分发，无第三方运行时依赖）：

- 兼容：`engines.dsh = ^0.4.0-rc.2`；配置由 DSH 自带的 Schemastery 校验（拿不到 schema 时优雅退化，仍可运行）
- 展示：`locale/en.json` + `locale/zh.json` + `icon.svg` + `docs/DETAIL*.md`（Plugin Manager 里显示标题、说明和详情页）
- 会话开关：该会话 `AGENTS.md` 里有 `<!-- qMemory:on -->` 才启用（**qMemory 独立开关**，项目只需这一行；可用 `QMEMORY_MARK` 环境变量覆盖）
- 路由（0.3）：`qmemory gate ... --cwd <session cwd>`，按项目找 `.qmemory/`；cwd 缺失 → fail-closed（不注入）
- 每轮 `user/message` → `python -m qmemory gate --json "<本轮问题>"` → 注入「回想 + 一条规则」（role=user、`source.kind=qmemory` 的自动消息；source.metadata 带 refs / due / impacts / version / form）
- 聊天 UI：非 `user` 来源不进入待处理 steering 列表；`client.js` 再用 Conversation 的 `exclusive` 事件定义认领这些消息，**正常注入气泡不显示**；消息仍在会话日志与模型历史里，回放/fork 不受影响。默认 `showTurnBar=actionable`：仅 due 或 impacts 非空时，把该注入渲染成紧凑记忆条（不恢复用户气泡）；`always`/`off` 可配；子进程失败提示仍用 user 来源，仍然显示
- 会话首轮 → `python -m qmemory brief`（每会话每个本地日最多一次；注入成功后才按项目落 `.qmemory/brief_sent.json`）
- 日志 / brief 状态落**会话项目**的 `.qmemory/`（不再写进 profile 目录）；gate 节流按会话计，不跨会话互相抑制
- 子进程失败时在本会话注入一次性提示（同会话/命令/错误不重复），详细原因写项目日志
- 判断台账工具（Host 侧注册，共 13 个）：0.6 的 `qmemory_search` / `qmemory_get` / `qmemory_review_queue` / `qmemory_add` / `qmemory_review` / `qmemory_revise` / `qmemory_use` / `qmemory_audit` / `qmemory_report`，以及 0.7/0.9 的 `qmemory_calibration` / `qmemory_archive` / `qmemory_restore` / `qmemory_delete`。写工具（add/review/revise/archive/restore/delete）默认 `writePolicy=ask`，由 DSH 工具审批强制；`direct` 仅显式 opt-in；读工具与 use 不审批。工具用异步子进程、无 shell 拼接
- 人类命令 `/qmemory`：`/qmemory queue` 看复核队列、`/qmemory report [--key K]` 看 Markdown 报告、`/qmemory ledger` 生成 `ledger/index.html`；由会话的 `commands` 服务注册，不走模型工具审批
- 配置项（带默认值）：`enabled` · `gate` · `brief` · `inject` · `jobTick` · `gateEveryMs` · `jobTickMs` · `timeoutMs` · `root` · `python` · `showTurnBar` · `writePolicy` · `gateMaxTokens`；详见 [`qmemory/plugin/README.md`](qmemory/plugin/README.md)

```bash
# 方式 A：DSH 插件页 → Add plugin → 选 qmemory/plugin（推荐，link 安装）
# 方式 B：脚本装到 profile（会改写 root / python 为本机路径）
python qmemory/plugin/install.py --profile desktop
python qmemory/plugin/install.py --disable / --enable / --uninstall
```

### MCP、可移植备份与历史同步（0.8/0.9）

- `qmemory mcp`：在 stdio 上提供 MCP JSON-RPC（`initialize` / `tools/list` / `tools/call` / `ping`）。
  默认只读；写工具（add/review/revise/use）只有加 `--allow-write` 才被发现并执行。适合接到任意 MCP 客户端。
- `qmemory bundle export --out qmemory-bundle.json`：导出所有表；`import --in …` 导入到空库，非空库默认拒绝，
`--merge` 才覆盖合并。bundle 用 SHA-256 校验完整性，**不加密**；在线多机同步仍不在当前版本。
  0.10.1 起 `export --dir memory` / `import --dir memory` 也会带 `sources.jsonl` / `evidence.jsonl`；
  bundle 仍是最完整的全表备份/迁移方式。
- `qmemory sync serve` + `push/pull/status`：0.9 的最小在线同步，**0.11 不再作为主线投入**（保留历史/实验兼容）。默认只绑 127.0.0.1，必须 Bearer token；
  传输 bundle、SHA-256 校验、pull 到非空库需 `--merge`。0.9.2 起可选 TLS：`serve --tls-cert/--tls-key`，
  客户端用 `--cafile` 验证（或显式 `--insecure` 仅用于测试）。0.9.4 起 push 带乐观并发控制：
  远端 hash 变了会拒绝；确需覆盖用 `--force`。它**仍不是 CRDT**。

本项目自己的 `AGENTS.md` 只有一行开关 + 四条纪律 + 命令表 —— **对 agent 的依赖只有一个开关**。

---

## 9. 与 dsh-mnemon 的对照

设计出发点是 2026-12-29 / 12-30 的内部审计稿（`dsh-mnemon 1.0.8`：16 维均分 7.13，R03 复算）：

- **不跟它拼** 抽象 / 分层 / 注入预算 / 同步 / 生态（让它）；
- **专打** 检索 / 反馈 / 验证 / 审计 四维：mnemon 在审计稿里是 6 / 4 / 2 / 7，qMemory 的设计目标是 9+；
- 详细 16 维对照（含「mnemon 分为审计稿评估、qMemory 分为设计目标/自评，非第三方评测」的说明）见
  [`docs/COMPARISON.md`](docs/COMPARISON.md)。

> **2026-12-31 校正**：npm 上的 dsh-mnemon 最新已是 **1.0.12**，16 维分只对应旧的 1.0.8 内部审计，
> 不能当作当前版本结论。现行对照见 [`docs/COMPARISON.md`](docs/COMPARISON.md) 的「公共信息核对」：
> 作为通用记忆平台，mnemon 在可见性、按需检索、Provider/同步/技能生态和产品化上明显更完整；qMemory 只守
> **可证伪的项目知识治理 + 本地轻量**这一条窄赛道，不在上面五个维度与它拼。

---

## 10. 目录结构

```
qMemory/
├── qmemory/                    # Python 包（0 依赖）
│   ├── __init__.py             # 版本 + 公开 API re-export
│   ├── __main__.py             # python -m qmemory
│   ├── core/                   # ① 核心实现（34 个模块，六层：存储→星图→回路→量化→观察→入口）
│   │   ├── store.py            # SQLite 十二张表（含 meta；schema v6；事务/迁移/readonly 检查）
│   │   ├── graph.py            # 亮度 / 边权 / 星等 / 星座 / star_map
│   │   ├── recall.py           # 词面 + 边遍历 + 亮度 + 可选 embedding（相关度下限 / scope 过滤）
│   │   ├── feedback.py         # shown / use / judge / 采用统计
│   │   ├── revise.py           # remember（必填三件套）/ revise / 冲突提醒
│   │   ├── verify.py           # 断言 / effective_due / 过期未复员（转 review 兼容）
│   │   ├── review.py           # 0.6 复核状态机 / review_queue / reopen
│   │   ├── impact.py           # 0.6 forward 影响传播 / fp 去重 / 收口
│   │   ├── report.py           # 0.6 审计报告（Markdown/JSON/redact）
│   │   ├── calibration.py      # 0.7 置信度校准（Brier/ECE）
│   │   ├── archive.py          # 0.7 归档/恢复/软删除
│   │   ├── ledger_ui.py        # 0.7 完整判断台账页（离线 HTML）
│   │   ├── mcp.py              # 0.8 MCP stdio 服务（默认只读）
│   │   ├── bundle.py           # 0.8 可移植备份 bundle（SHA-256）
│   │   ├── sync.py             # 0.9 最小在线同步（HTTP + token + bundle）
│   │   ├── embeddings.py       # 0.9.1 可插拔本地 embedding provider
│   │   ├── views.py            # 0.9.3 Source / RRFStrategy / token budget
│   │   ├── ingest.py           # 0.10 sources/evidence JSONL 批量摄取
│   │   ├── emerge.py           # 涌现候选 scan / accept（有动作）/ dismiss
│   │   ├── score.py            # 16 指标 + 健康度 + 公式
│   │   ├── audit.py            # 审计台（13 条规则，含 legacy-edge-direction）
│   │   ├── export.py           # 兼容：memory/ Markdown 视图（含证据段/JSONL sidecar）
│   │   ├── ui.py               # 单文件静态星图
│   │   ├── gate.py             # 插件每轮注入（多域加权 RRF）/ brief
│   │   ├── scopes.py           # 0.3 多域 + 0.11 项目注册表 / 显式共享（带证据）
│   │   ├── jobs.py             # 0.4 jobs / fanout（不进 nodes）
│   │   ├── admin.py            # 0.5 qmemory serve：本机 API + 空间切换
│   │   ├── console_ui.py       # 0.11 深色星云管理台模板
│   │   ├── sdk.py              # 0.11 公开 QMemory SDK
│   │   ├── trail.py            # 独立审计台账 audit.log（sha 链）
│   │   ├── bench.py            # benchmark
│   │   ├── cli.py              # qmemory 命令行
│   │   └── config.py / util.py
│   ├── plugin/                 # ② DSH 薄壳插件（随包分发，不单独占顶层）
│       ├── cordis.patch.yml
│       ├── package.json
│       ├── lib/{index.js,runner.js,tools.js}
│       └── install.py
│   └── demo/                   # ③ 公开 Demo 数据（包内 SQL，不依赖私有库）
│       ├── __init__.py
│       ├── qmemory-demo.sql
│       └── README.md
├── bench/                      # corpus.jsonl / golden.jsonl / golden_hard.jsonl（+ README）
├── tests/                      # 256 个单元测试（32 个 test_*.py + _base.py + README + js/，见 tests/README.md）
├── docs/                       # DESIGN / METRICS / COMPARISON / STRUCTURE / BENCHMARK / DESIGN_SCOPES · 推广页 index.html · 静态 Demo demo/index.html
├── templates/investing/        # 投研领域模板（可选）
├── examples/                   # quickstart.py / load_seed.py
├── rust/qmemory_fast/          # 可选 Rust PyO3 热路径（默认不装；见 rust/qmemory_fast/README.md）
├── .github/workflows/          # CI：unittest + bench
├── AGENTS.md · LICENSE · pyproject.toml · .gitignore · .gitattributes
```

> **目录规划（每个目录放什么、新文件该放哪、运行期目录约定）见 [`docs/STRUCTURE.md`](docs/STRUCTURE.md)；
> 测试目录见 [`tests/README.md`](tests/README.md)。**

**运行期目录（不入 git）**：`.qmemory/`（SQLite 真源）· `memory/`（`qmemory export` 导出）· `ui/index.html`（`qmemory ui` 生成）。
删 `memory/` 或 `ui/` 不丢数据；删 `.qmemory/qMemory.db` 才是真删库。

---

## 11. 路线图

- **0.1**：七张表 + recall + verify（三件套）+ stat 6 指标 + audit 9 规则 + emerge + export/import + 静态星图 + plugin 薄壳 + bench + 111 测试
- **0.2**：独立会话开关 `<!-- qMemory:on -->`（不再依赖 qFrame）· 默认 DB `qMemory.db`（旧 `qmemory.db` 自动迁移）
- **0.3**：多域（profile / shared / project）+ 按项目路由（`gate --cwd`）；31 条审计缺陷清零（相关度下限、edge 不掩种子、rel 0.7…）
- **0.4**：harness 域（`QMEMORY_HARNESS`，白名单校验）· `jobs`（`job add/tick/log`，无 daemon、session/event 触发）· `fanout`
- **0.5**：`qmemory serve` 本地管理台（只绑 127.0.0.1 + token + 只读模式）· 回合记忆栏 `qmemory last` · `audit.log` sha 链
- **0.5.1**：DSH 插件打磨 —— `engines.dsh` / 原生 Config schema、locale + 图标 + 详情页、项目级日志与 brief 状态、按会话节流、失败可见提示；Host 用 `source.kind=qmemory` 并配合 Client 半壳隐藏正常注入气泡（模型仍可见、回放不变）
- **0.6.0**：可证伪判断台账 —— SQLite v3（reviews / impacts / confidence / edge direction / assert migration）；review 状态机与 `reopen`；影响传播与人工收口；review queue / effective due；`review` / `review-queue` / `impact` / `report` CLI；9 个 DSH 工具与 Host 审批；source metadata 与紧凑记忆条；11 指标
- **0.7.0**：判断台账继续补全 —— schema v4 归档字段；置信度校准 Brier/ECE；`calibration` / `archive` / `restore` / `delete` / `ledger`；完整判断台账离线页与管理台 `/ledger`；ruff/mypy/wheel/CI 验证
- **0.8.0**：平台接口起步 —— MCP stdio 服务（默认只读，`--allow-write` 才开放写工具）；可移植 bundle 备份/迁移（SHA-256 校验）；JSON-RPC tools/list、tools/call
- **0.9.0**：最小在线同步 —— `qmemory sync serve/push/pull/status`；HTTP + Bearer token、bundle SHA-256、显式 merge；默认只绑 127.0.0.1，不提供 TLS；DSH 工具扩到 13 个
- **0.9.1**：可插拔本地 embedding provider —— `QMEMORY_EMBEDDER_CMD` 本地命令基于 stdin/stdout JSON 编码；`search`、MCP、gate 接入，gate 在 provider 失败时回退词面
- **0.9.2**：同步支持可选 TLS（服务端 cert/key、客户端 CA/`--insecure`）；`trail verify/tail` 审计链校验
- **0.9.3**：Source/RRFStrategy/View 分层；gate 可选 `gateMaxTokens` token 预算与 `approx_tokens` 元数据；DSH 插件可配 `gateMaxTokens`
- **0.9.4**：同步 push 的乐观并发控制（`If-Match`/`If-None-Match`，冲突 409，`--force` 显式覆盖）；同步游标不进 bundle
- **0.9.5**：DSH 原生 `/qmemory` 会话命令（queue/report/ledger），Client/CLI 之外的第三种入口
- **0.10.0**：schema v5 投研/学习证据层 —— `sources` / `evidence`、`source/evidence` CLI、`ingest` JSONL 批量摄取、report/get/bundle 接入
- **0.10.1**：R12 修复 —— reopen 不带 assert 时重置该节点 false 断言；delete 的 `archive_reason` 带 `deleted:` 标记；source/evidence 改自然键并部分 upsert；export/import 保留证据层（md 证据段 + JSONL sidecar）
- **0.11.0**：单机多项目与可视化 —— 项目注册表、显式共享（带来源/证据）、公开 `QMemory` SDK、深色星云管理台、DB-only 迁移；不投入多机同步
- **0.11.1**：管理台换用 `docs/index.html` 同款星座 logo，并加 favicon
- **0.12.0**：投研结果/复盘闭环 —— schema v6 `outcomes`、收益率/基准/alpha/回撤/催化剂、4 个证据/结果指标、结果页签与管理台体检、本地 HTTP `QMemoryClient`、检索分词缓存、大星图节点上限
- **0.12.1**：星图交互修复 —— 点空白/按 Esc/按钮清除高亮；节点拖拽固定点生效，边随节点拉长
- **1.0.0（当前）**：正式发布 —— 包内脱敏 Demo SQL（`qmemory demo`）、独立用户级 Demo 库、1.0 文档与 GitHub Pages 更新
- **1.0 之后（计划）**：文档/块/向量仓库、lead engine、星等/衰减时间轴回放

---

## 开发与测试

```bash
python -m pytest -q                       # 256 passed
python -m unittest discover -s tests      # 同样 256 个（标准库，无第三方依赖）
python -m qmemory bench                   # 复跑 benchmark
```

CI：`.github/workflows/ci.yml`（Python 3.11 / 3.12 上跑 unittest + bench）。

审计准备：R11 证据包见 [`docs/AUDIT_READINESS_0.9.5.md`](docs/AUDIT_READINESS_0.9.5.md)（自评 16 维、复跑命令与未关闭缺口）。

R12 修复记录：见 [`docs/AUDIT_RESPONSE_R12.md`](docs/AUDIT_RESPONSE_R12.md)（QM-76/77/78/79 逐条关闭与复跑结果）。

投研/学习证据层：见 [`docs/DESIGN_0.10.md`](docs/DESIGN_0.10.md)。

0.11 单机多项目与可视化：见 [`docs/DESIGN_0.11.md`](docs/DESIGN_0.11.md)；公开 SDK/API：见 [`docs/API.md`](docs/API.md)。

0.12 结果/复盘与成本优化：见 [`docs/DESIGN_0.12.md`](docs/DESIGN_0.12.md)。

## 可选 Rust 热路径（实验）

qMemory 默认仍走纯 Python，安装不需要 Rust。若想验证只替换检索热路径的效果：

```bash
python -m pip install maturin
cd rust/qmemory_fast
maturin build --release
python -m pip install --force-reinstall target/wheels/qmemory_fast-*.whl
```

```powershell
$env:QMEMORY_FAST = "1"
qmemory search "PB 分位 估值"
```

扩展提供 `qmemory_fast.text_scores(nodes, query)`，内部用 token 整数驻留和字段
token ID 缓存；`recall.py` 在 `QMEMORY_FAST=1` 且扩展可导入时切换过去，否则回退
纯 Python。它是**可选的独立 wheel**，不在主 qMemory wheel 里，也不改变默认的
0 第三方依赖。1522 节点库上，warm `text_scores` 从 **143ms → 34ms（4.2×）**，
端到端 `recall.recall` 从 **190ms → 95ms（2.0×）**；SQLite 读取和浏览器星图不受影响。

构建细节、Windows GNU/MSVC 注意事项和复跑方式见
[`rust/qmemory_fast/README.md`](rust/qmemory_fast/README.md) 与
[`bench.py`](rust/qmemory_fast/bench.py)。

## License

MIT © 2026 quickstudy (Thomas Yang)
