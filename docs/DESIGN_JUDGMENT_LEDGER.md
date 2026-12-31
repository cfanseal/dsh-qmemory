# qMemory 0.6 设计提案：可证伪判断台账（Judgment Ledger）

| 项 | 值 |
|---|---|
| 状态 | **IMPLEMENTED · 0.6.0 · R10 复审通过** |
| 目标版本 | **0.6.0**（核心闭环）；0.7.0 仅作路线衔接 |
| 基线 | qMemory 0.5.1 · SQLite schema v2 |
| 日期 | 2026-12-31 |
| 关联文档 | [COMPARISON.md](COMPARISON.md) · [DESIGN.md](DESIGN.md) · [README.md](../README.md) |
| 主要落点 | `qmemory/core/store.py` · `verify.py` · `revise.py` · `audit.py` · `gate.py` · `cli.py` · `qmemory/plugin/` |
| 审计响应 | 已按 R08/R09 修订：QM-67~72 见 §13.2，QM-73~75 见 §13.3 |

> 标记：✅ 0.5.1 已有；🔧 本提案新增；⏭ 明确不做或延后。
>
> **一句话定位**：Hindsight 让 agent 记住并学会；qMemory 让研究者的判断**可证伪、可复核、可追责**。
> 本提案不追求通用记忆平台的功能数量，只把“判断审计”这条窄赛道做成闭环。
>
> **实现状态（0.6.0）**：设计中的核心闭环已落地，验收项 A1–A25 对应测试见 `tests/test_ledger.py`、`tests/test_report_ledger.py`、`tests/test_cli_ledger.py` 与 `tests/js/plugin.test.mjs`；§13.4 中 DSH API spike 已在本机 0.4.0-rc.2 上完成，存量边方向清单由 `qmemory audit` 的 `legacy-edge-direction` 持续提供，0.6.1 仍单独验证 gate 异步时序。

---

## 1. 背景与胜负判断

### 1.1 竞争事实

- 通用记忆平台已经很强：Hindsight（上游仓库约 7.7 万 star）有事实/信念/意见分层、retain/recall/reflect、时间图、自动捕获、Postgres、多模型接入和 DSH 原生集成；dsh-mnemon（约 1.4 千 star）有 DSH 原生 UI、三层记忆、Provider、同步和技能体系；OpenViking（约 4.4 万 star）、agentmemory（约 3.1 万 star）也各有成熟生态。
- qMemory 在**通用检索、生态、同步、产品化**上短期不可能追上，也不应追。
- 但在“投研/研究项目的可证伪判断台账”这一细分场景，公开产品普遍以“记住、召回、自动学习”为中心，极少把**逐条判断的证伪条件、到期复核、人工签核、影响传播和审计报告**作为一等产品契约。

### 1.2 本提案的胜负定义

不按 star、功能数量或 LongMemEval 分数定义胜负。按下面 5 个任务定义：

1. 5 分钟内回答：“我们现在相信什么？”
2. 5 分钟内回答：“为什么相信？证据是什么？”
3. 5 分钟内回答：“什么会证明我们错了？”
4. 5 分钟内回答：“到期复核了没有？谁签核的？”
5. 5 分钟内回答：“结论改过几次？这次证伪/修订影响了哪些下游判断？”

**如果 qMemory 0.6 不能把上述五个问题变成 DSH 里的日常操作，而仍只是 CLI 里的几个命令，则本提案失败。**

### 1.3 要超过 Hindsight 的结构性差异

| Hindsight 的强项 | qMemory 的窄赛道差异 |
|---|---|
| 自动把对话/经历沉淀为信念，并自动更新置信度 | 不自动改判断；所有 verdict 变更必须有可审计 review 和人工签核 |
| 记忆会“学习” | 判断会“被复核”；证伪和修订产生可追踪的影响 |
| 通用 agent memory，跨项目/多 Provider | 项目内、本地 SQLite、零第三方运行时依赖 |
| 大规模检索和生态 | 项目内小规模判断的高精度与证据链；不追通用检索冠军 |

**qMemory 的优势必须从“已实现验证语义”升级为“每天真的运行验证流程”。**

---

## 2. 范围

### 2.1 0.6.0 范围（可验收）

- 🔧 **DSH 原生工具**：read/write 工具、审批策略、异步子进程、结构化 JSON。
- 🔧 **Review 闭环**：复核队列、复核动作、verdict 状态机、review 历史。
- 🔧 **影响传播**：证伪/修订/矛盾产生 impact，下游节点进入待复核；复核后自动收口。
- 🔧 **审计报告**：按 key/日期范围/版本导出 Markdown/JSON 报告。
- 🔧 **可见但不打扰**：注入源 metadata 供 Client 半壳渲染“可操作记忆条”；默认只在有到期/影响时出现，不恢复原始气泡。
- 🔧 **Schema v3**：`nodes.confidence`、`reviews`、`impacts`；v2→v3 自动迁移与迁移前备份。
- 🔧 **质量指标与回归基准**：新增 falsifier coverage、review on-time、open impact 等指标与 ledger 回归场景。
- ✅ 复用：`as_of`、`falsified_by`、`verdict`、`asserts`、`uses`、`audit.log`、四域、gate/brief、`qmemory serve`、投资模板种子。

### 2.2 明确不做（0.6.0）

- ⏭ 通用检索引擎/embedding Provider 集成、LongMemEval/LoCoMo 冲榜。
- ⏭ 云同步、Git 同步、团队多用户、外部 Provider、技能市场。
- ⏭ 自动 verdict 更新、自动 revise、自动接受模型建议。
- ⏭ 完整投资论点/仓位/收益账本；这是 0.7.0。
- ⏭ 外部行情/基本面数据自动校验；这是 0.7.0+。
- ⏭ 完整 DSH 原生记忆管理页；0.6.0 先做最小“可操作记忆条 + 工具 + 报告”，0.7.0 再做完整页面。

### 2.3 对 0.6 原有路线图的调整

原 README 0.6 列了“时间轴回放、diff、embedding Provider、PyPI/MCP”。本提案建议将 0.6.0 改为判断台账核心；原项安排：

- 时间轴回放 / diff：与投资论点结果页一起进入 **0.7.0**。
- embedding Provider：**0.7.0 或更晚**；0.6.0 先保证证据优先和精确召回。
- PyPI / MCP：发布/接入问题，不与判断台账核心混在同一个版本。

---

## 3. 用户与核心流程

### 3.1 目标用户

- 个人投资者 / 研究员：自己维护研究库，重视判断可追溯、可复盘。
- 小型研究团队（本地/单用户先跑通）：需要“判断审计报告”作为讨论底稿。
- 使用 DSH 做投研/学习/创意工作的用户：希望记忆不是黑盒。

### 3.2 用户故事（0.6.0 验收场景）

| 编号 | 故事 | 通过标准 |
|---|---|---|
| US-1 | 我在对话里形成一个判断，希望模型把它记下来 | 模型调用 `qmemory_add`；DSH 显示审批；用户批准；缺 `as_of`/`falsified_by` 直接拒绝 |
| US-2 | 我打开下一轮对话，想知道有哪些判断该复核 | `qmemory_review_queue` 返回到期断言/过期节点/open impacts；记忆条显示计数 |
| US-3 | 我对一条判断做复核：证据支持/反驳/证据不足 | `qmemory_review` 记录 decision、evidence、actor；verdict/断言状态按规则更新 |
| US-4 | 一条判断被证伪，依赖它的结论怎么办 | 自动生成 impacts；终审列表和记忆条看到“受影响”；复核后可关闭 |
| US-5 | 我修订了一条判断 | 旧节点 superseded；新节点 supersedes；下游节点收到“需按新版本复核”影响 |
| US-6 | 我要把过去一季度的判断变化交给同事审计 | `qmemory report --since ... --format md` 输出证据、verdict、reviews、修订链、impacts |

### 3.3 关键流程（文字时序）

```
用户提问
  → Host gate（已存在）注入 recall/brief（source.kind=qmemory）
  → 模型用 qmemory_search / get / review_queue 读取
  → 模型调用 qmemory_add / review（需要审批）
  → core.review 在一笔事务里写 reviews / 更新 asserts / 更新 verdict / 生成 impacts
  → Client 记忆条读取注入 source metadata，显示“到期/影响”摘要
  → 用户通过 DSH 审批或 CLI 确认
```

---

## 4. 总体架构

```
┌──────────────────────── DSH Host ────────────────────────┐
│ plugin/lib/index.js  (config, gate/brief, source meta)   │
│ plugin/lib/tools.js  (DSH tools, approval, async spawn)  │
│                 │  JSON over stdin/stdout                 │
│                 ▼                                        │
│      python -m qmemory <command> --json                  │
└──────────────────────────────────────────────────────────┘
                         │
┌──────────────────────── Python core ─────────────────────┐
│ cli.py → review.py / impact.py / verify.py / revise.py   │
│ store.py (schema v3, transaction, migrations)            │
│ audit.py / score.py / gate.py / report.py                │
│                    │                                     │
│          .qmemory/qMemory.db (唯一真源)                   │
└──────────────────────────────────────────────────────────┘

┌──────────────────────── DSH Client ──────────────────────┐
│ client.js：按 source metadata 渲染紧凑记忆条（无原始气泡）│
│ 0.7.0：完整“判断台账”页面                                 │
└──────────────────────────────────────────────────────────┘
```

### 4.1 模块落点

| 模块 | 职责 | 0.6 变化 |
|---|---|---|
| `qmemory/core/store.py` | 表、CRUD、事务、迁移 | schema v3；`transaction()`；review/impact CRUD |
| `qmemory/core/verify.py` | 到期断言、stale、verdict 回写 | 复核动作统一走 review 服务；保留旧 CLI 兼容 |
| `qmemory/core/revise.py` | remember/revise | revise 生成旧版本 impacts；旧版本 pending asserts 处理 |
| 🔧 `qmemory/core/review.py` | review 决策、状态机、事务编排 | 新建 |
| 🔧 `qmemory/core/impact.py` | 依赖图遍历、impact 创建/收口 | 新建 |
| 🔧 `qmemory/core/report.py` | 审计报告 Markdown/JSON | 新建 |
| `qmemory/core/score.py` | 指标 + 公式 | 新增指标 |
| `qmemory/core/cli.py` | CLI 入口 | 新命令 + `--json` |
| `qmemory/core/gate.py` | 注入文本/结构化 metadata | 增加 review digest/metadata |
| `qmemory/plugin/lib/index.js` | Host 插件 | source metadata、review digest |
| 🔧 `qmemory/plugin/lib/tools.js` | DSH 工具注册 | 新建 |
| `qmemory/plugin/client.js` | Client 半壳 | 记忆条；继续隐藏正常注入气泡 |
| `docs/` | 设计/口径/验收 | 本文件 + 更新 METRICS/README |

---

## 5. 数据模型：schema v3

### 5.1 现状（0.5.1 / v2）

- `nodes`：claim、`as_of`、`falsified_by`、`verdict`、hits/shown/...、stage，已有 `supersedes/superseded_by`。
- `asserts`：待验证断言，`status ∈ pending|true|false|void`，`key` 可关联节点，`due`。
- `uses`：采用/拒绝记录；`findings`：审计发现（规则 + 状态）；`edges`：有向边。
- `audit.log`：sha 链台账。

### 5.2 新增字段与表（提案）

```sql
-- confidence：主观置信度，和“证据 verdict”分开；0.6 先存储、展示，不改变亮度/检索排名。
ALTER TABLE nodes ADD COLUMN confidence REAL NOT NULL DEFAULT 0.5;

-- 边方向：0.6 之后新建的 impact 边写 forward；存量边迁移为 legacy，不参与自动传播。
ALTER TABLE edges ADD COLUMN direction TEXT NOT NULL DEFAULT 'legacy';

-- revise 默认把 pending asserts 迁到新版本；记录迁移来源，便于审计（QM-R08-5）。
ALTER TABLE asserts ADD COLUMN migrated_from TEXT;

-- 每次人工/模型复核的不可变记录；review 是 verdict 变更的唯一入口。
CREATE TABLE IF NOT EXISTS reviews(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    key TEXT NOT NULL,
    assert_id INTEGER,
    decision TEXT NOT NULL,          -- supported | falsified | inconclusive | void | deferred | reopen
    evidence TEXT NOT NULL DEFAULT '',
    note TEXT NOT NULL DEFAULT '',
    actor TEXT NOT NULL,             -- user | model | cli | admin（谁批准/执行）
    requested_by TEXT NOT NULL DEFAULT 'user',  -- user | model | emerge | cli
    previous_verdict TEXT,
    next_verdict TEXT,
    -- inconclusive/deferred/reopen 的节点级/断言级排期；不修改 asserts.due（QM-R08-2）
    due_after TEXT,
    -- 0.6 仅存储；0.7 用于置信度校准
    confidence_after REAL,
    request_id TEXT UNIQUE,          -- 幂等重试键；空串归一化为 NULL（NULL 不参与去重，见 §6.5）
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_reviews_key ON reviews(key);
CREATE INDEX IF NOT EXISTS idx_reviews_assert ON reviews(assert_id);
CREATE INDEX IF NOT EXISTS idx_reviews_created ON reviews(created_at);

-- 证伪/修订/矛盾产生的下游影响；与审计 findings 分开，避免把“审计规则告警”和“判断依赖”混在一起。
CREATE TABLE IF NOT EXISTS impacts(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_key TEXT NOT NULL,
    target_key TEXT NOT NULL,
    reason TEXT NOT NULL,            -- falsified | revised | contradicted
    source_ref TEXT NOT NULL,        -- review:<id> / revise:<old>-><new> / clash:<key>
    depth INTEGER NOT NULL DEFAULT 1,
    path TEXT NOT NULL DEFAULT '[]', -- JSON: [{"from":...,"rel":...,"to":...}]
    status TEXT NOT NULL DEFAULT 'open', -- open | reviewed | ignored
    created_at TEXT NOT NULL,
    resolved_at TEXT,
    resolved_by TEXT,
    fp TEXT NOT NULL                  -- sha1(source_key|target_key|reason)；不含 source_ref（QM-R08-1）
);
CREATE INDEX IF NOT EXISTS idx_impacts_target ON impacts(target_key, status);
CREATE INDEX IF NOT EXISTS idx_impacts_source ON impacts(source_key, status);
-- 只对“open”的 impact 去重；已关闭的历史 impact 保留，后续事件可生成新的 open 行。
CREATE UNIQUE INDEX IF NOT EXISTS idx_impacts_open ON impacts(fp) WHERE status='open';
```

### 5.3 设计选择

- **不新增 drafts 表**：0.6.0 的 DSH 写工具通过 DSH 审批（见 §7.2）；后台自动捕获/候选队列放在 0.7.0。
- **不新增 `findings` 字段**：impact 是可收口的依赖告警；findings 继续只表达审计规则发现（缺 falsifier、stale、orphan 等）。
- **不改变 `asserts.due`/status 的既有语义**：`inconclusive/deferred` 记录在 `reviews`，对应 assert 保持 pending；**原始 `asserts.due` 不改写**，排期只在 `reviews.due_after`，队列用“最新 due_after 或 asserts.due”计算有效到期（QM-R08-2）。`true/false/void` 仍映射到原状态。
- **不新增 `last_reviewed_at` 等冗余列**：按 `reviews` 查询。
- **不改变亮度公式**：`confidence` 不进入 brightness/检索，避免 0.6 引入检索回归；0.7 再做校准。0.6 必须在 `get`/`report`/`export` 中展示 confidence，否则该字段不进入 0.6（QM-R08-7）。
- **边方向必须显式**：`direction='forward'` 才参与影响传播；`legacy` 存量边只进入审计清单，不自动传播（QM-R08-4）。新 `qmemory link` 写入 forward 并打印“A supports B”。

### 5.4 迁移与回滚

1. 打开 v2 库时，发现 `meta.schema_version != 3`：先备份到 `<db 目录>/backups/qMemory-v2-<YYYYMMDD-HHMMSS>.db`，再执行迁移。
2. 迁移只做加列/建表/建索引；不改现有行；`nodes.confidence` 默认 0.5。
3. 迁移失败必须保留原库并报错；不要静默半迁移。
4. 迁移测试：用 v2 夹具（含 nodes/asserts/edges/uses/findings）打开 → 校验新表/旧行完整 → 执行旧 CLI 回归。
5. 回滚：v3 库不能降级给 v2 读；回滚用备份恢复。备份文件的保留策略在 0.6.0 固定为**不自动删除**（本地单机，量小）。
6. **只读路径（QM-R08-3）**：`Store(readonly=True)` 在 v2 库上不得跳过版本检查。先读 `meta.schema_version`；`< 3` 时抛 `SchemaUpgradeRequired`（附“先跑一次可写命令完成升级”的提示），不查询 v3 列；`admin.py` 启动时做同样检测并给出可见错误。升级只允许一次可写 open。
7. **存量边**：迁移只把 `edges.direction` 设为 `legacy`；`audit` 新增 `legacy-edge-direction` 清单，人工用新命令确认后才转 forward。

---

## 6. 状态机与算法

### 6.1 verdict 状态机

现状：任何 `assert_judge` 都能直接改 `node.verdict`；同一节点可以反复 true/false 覆盖。提案收紧：

```
pending ──review(supported)──> supported
pending ──review(falsified)──> falsified
supported ──review(falsified)──> falsified（历史记录保留在 reviews）
falsified ──review(reopen)──> pending（必须带 evidence + note；只重开复核，不直接相信）
falsified ──review(supported)──> 拒绝；必须 revise 改变命题，或先 reopen
inconclusive / deferred ──> verdict 不变，排期写 reviews.due_after，节点继续 pending
void ──> verdict 不变；断言不再适用
superseded / retired 节点 ──> 不允许普通 review；只能看历史或 revise
```

- 这个规则会让旧 CLI `qmemory assert judge true` 在 falsified 节点上返回错误，并提示用 `reopen` 或 `revise`；这是有意的行为变更，需要更新测试和文档。
- **revise 默认迁移 pending asserts**（R08 第 5 问）：旧版本的 pending asserts `key` 改为新版本，写 `asserts.migrated_from=old_key`，due 保留；只有显式 `revise --new-proposition` 才把 pending asserts 置 void（写 audit.log，不假装成人工 review）。旧节点已有 true/false 历史保留。 
- `reviews` 是 verdict 变更的唯一入口；`assert_judge` 在内部转调 review 服务（见 §7.1），避免两套逻辑。

### 6.2 review decision 映射表

| decision | 必须提供 | assert 状态 | node.verdict | 排期（reviews.due_after） | impact |
|---|---|---|---|---|---|
| `supported` | `evidence` 非空 | `true`（有 assert 时） | `supported` | 不改 | 不生成 |
| `falsified` | `evidence` 非空 | `false`（有 assert 时） | `falsified` | 不改 | 从源节点向下游生成 |
| `inconclusive` | `evidence` 或具体 note；`due_after` 必填 | 有 assert：保持 `pending`；无 assert：仅节点级 | 不变 | 写 `due_after`；不改 asserts.due | 不生成 |
| `deferred` | `due_after` 必填 | 有 assert：保持 `pending`；无 assert：仅节点级 | 不变 | 写 `due_after`；不改 asserts.due | 不生成 |
| `reopen` | `evidence` + `note` 非空 | 有 assert：false → pending | falsified → pending | 可选 `due_after` | 不生成；并收口此前 falsified 产生的 open impacts（见下） |
| `void` | `assert_id` 必须存在 | `void` | 不变 | 不改 | 不生成 |

- `actor` / `requested_by` 必须写入；模型通过 DSH 工具发起时 `requested_by=model`，用户审批后 `actor=user`。直接 CLI 是 `requested_by=user, actor=user`。
- `supported/falsified` 的 `evidence` 不能为空；避免“空证据改 verdict”。
- `review` 对 `superseded/retired` 节点拒绝；对 `falsified` 节点允许 `reopen` 或 `void`（把旧断言作废），拒绝 `supported/falsified` 等直接改判。
- **stale 无 assert 也能续期**：`inconclusive/deferred` 允许 `assert_id=NULL` + `due_after`，作为节点级排期；到期前该 stale 节点不出现在队列（QM-R08-69）。
- **reopen 必须回收旧影响（QM-R09-74）**：在同一事务里把 `source_key=key AND status='open' AND reason IN ('falsified','contradicted')` 的 impacts 置 `ignored`，`resolved_by='reopen:<review id>'`，并在 review.note 记录；`reason='revised'` 的 impacts 不关闭（修订版本仍存在，需另行复核）。避免“重开复核后下游一直被标受影响”。
- **assert 必须是该节点的**：`assert_id` 不存在报 `assert_not_found`；`assert.key` 非空且不等于 key 报 `assert_key_mismatch`；`assert.key` 为空时在同一事务里绑定为 key。
- 未知 key 报 `unknown_key`，不产生任何写入。
- `void` 对已经 true/false 的断言，是否允许？建议允许，但必须记录；不修改 verdict；用于“断言本身不适用了”。

### 6.3 复核队列（review_queue）

```text
review_queue(today) =
    due_asserts      = pending asserts where effective_due(assert) <= today
  + stale_nodes      = verify.stale_nodes(store, today)
                       minus nodes where:
                         latest node-level due_after > today
                         OR any pending assert of the node has
                            latest assert-level due_after > today
  + open_impacts     = impacts where status='open'
  + orphaned_asserts = pending asserts whose key 是 superseded/retired

effective_due(assert) =
    max( latest reviews.due_after where assert_id=assert.id
           and decision in {inconclusive, deferred, reopen} and due_after is not null,
         latest reviews.due_after where assert_id IS NULL and key=assert.key
           and decision in {inconclusive, deferred, reopen} and due_after is not null )
    if any due_after exists
    else assert.due

// **永不改写 asserts.due**；原始 due 仍是 review_on_time_rate 的分母口径（QM-R08-2）。
```

输出按优先级排序：`open_impacts (error)` > `due_asserts (warn)` > `stale_nodes` > `orphaned_asserts`，每组按 due/key 稳定排序。`qmemory review_queue --json` 返回分组与总数，CLI/工具/记忆条共用同一口径。

- `stale_nodes` 的复核可以没有 assert：`qmemory review <key> --decision supported|falsified --evidence ...` 即可；也可以 `--decision deferred --due-after YYYY-MM-DD` 做节点级续期（`assert_id=NULL`），到期前从队列隐藏（QM-R08-69）。
- **节点级与断言级互不掩盖（QM-R09-73）**：`due_asserts` 的 effective_due 同时取该 assert 级与该 key 节点级的最新 due_after 的 max；`stale_nodes` 的隐藏条件同时检查节点级和任一 pending assert 级的未来 due_after。两层排期在两条队列路径上必须对称。
- `open_impacts` 的 target 节点复核后，自动把该 target 的 open impacts 置为 `reviewed`（仅当本次 decision 为 supported/falsified/void；inconclusive/deferred 保持 open）。
- `orphaned_asserts` 正常情况下由 `revise` 迁移 pending asserts 到新版本，不应存在；保留该组作为迁移/异常兜底。

### 6.4 影响传播算法

**方向约定（必须写入 README/DESIGN/METRICS 并用于审计）**：`edges.a --rel--> edges.b` 表示 a 对 b 的关系。`supports` 表示 a 支持 b；`applies` 表示 a 适用于 b；`migrates` 表示 a 迁移到 b。因此从被证伪/被修订的 a 出发，沿 **a→b 的出边**找受影响判断。

**存量边的过渡（QM-R08-4）**：

- v3 迁移后所有存量边 `direction='legacy'`；**legacy 边不参与 0.6.0 自动传播**。
- `audit` 新增 `legacy-edge-direction` 清单（只列 supports/applies/migrates）；用户用 `qmemory link` 重新确认/写入 forward 后才参与传播。
- 新 `qmemory link` 对 impact 类关系写 `direction='forward'`，并打印确认句“A supports B → B 依赖 A 的支持”；非 impact 关系也写 forward，但仅作元数据。
- **Store.edge_add 的 upsert 必须写 direction（QM-R09-75）**：`ON CONFLICT(a,b,rel) DO UPDATE SET ... direction=excluded.direction`；`qmemory link` 显式传 direction；测试覆盖 legacy 边 re-link 后转 forward，且 audit 清单清掉。

```
IMPACT_RELS = {supports, applies, migrates}
TENSION_RELS = {contradicts}   # 仅 1 跳，生成 reason=contradicted，不自动“反向支持”
MAX_DEPTH = 2（配置可到 3）
```

算法：

1. 以 `source_key` 为起点，只走 `direction='forward'`、`rel ∈ IMPACT_RELS` 的边；过滤 `stage ∈ {active, settled}` 的节点；已 retired/superseded 不作为新的受影响目标。
2. 对 `IMPACT_RELS` 做 BFS，记录 path（from/rel/to），最大 `MAX_DEPTH`；强连通用 visited 去重。
3. 对 `TENSION_RELS` 只看 1 跳：若 a 被证伪，b 被标记 `contradicted`（提示“不要自动反向支持，需人工复核”）。
4. 每个目标生成一条 impact，`fp = sha1(source_key|target_key|reason)`（**不含 source_ref**）；同一 fp 已有 `status='open'` 行时只更新 `source_ref/path`，不新建；已有行已关闭时才新建新的 open 行（保留历史）。
5. `source_ref`：falsified → `review:<id>`；revised → `revise:<old>-><new>`；contradiction → `clash:<key>`。`source_ref` 仅作为审计来源，不参与去重键。
6. impact 和 review/verdict/assert 更新在**同一事务**中完成；失败全部回滚。
7. `qmemory impact resolve <id> --status ignored|reviewed --note ...` 可手工收口；正常路径是通过对 target 做复核自动收口。

**为什么不做无限传递**：会把整个研究库染红；默认 2 跳 + 人工收口，宁可少报，不要误报。误报率要纳入 ledger 基准。

### 6.5 幂等、事务、并发

- `Store.transaction()` 使用 `BEGIN IMMEDIATE`；review + assert + node + impacts 为一笔。
- `reviews.request_id UNIQUE`；**空串/空白归一化为 NULL**；只有非空 `request_id` 才幂等（NULL 允许多行）。重试同 `request_id` 返回已有 review，不重复生成 impacts（QM-R08-72）。
- 工具调用串行化通过 SQLite 写事务；`PRAGMA busy_timeout` 默认 5000ms；跨进程并发写超时返回稳定错误码。gate 只读；工具写事务不与 gate 抢同一写锁（QM-R08-8）。
- `Store` 现在各方法自行 commit；0.6 需要抽出一层事务上下文，审计时重点看回滚测试。
- 审计台账 `audit.log` 增加 `review`、`impact`、`report` 事件；仍然 prev/sha 链。

### 6.6 置信度与结果（0.7 衔接）

- 0.6 存储 `nodes.confidence` 和 `reviews.confidence_after`，不参与检索/亮度。
- 0.6 的 `qmemory get`、`report`、`export` 必须展示 confidence；若实现无法展示，则该字段整体延后到 0.7（QM-R08-7）。
- 0.7 将置信度与实际结果（判断后续是否被支持/证伪、投资结果）做 Brier/校准统计；**不在 0.6 承诺**。
- 不在 0.6 自动更新 confidence；只有 review 可以更新。

---

## 7. 接口设计

### 7.1 CLI（用户和 DSH 工具共用）

新增命令（具体 argparse 名称以实现评审为准，语义固定）：

```bash
# 复核：false 示例；没有 assert 时可不传 --assert
qmemory review thesis.valuation --decision falsified \
  --evidence "2026Q4 财报显示毛利率连续两季低于假设" \
  --assert 12 --note "下游再评估" --json

# stale 节点（没有 assert）也可以排期，不改 asserts.due
qmemory review thesis.valuation --decision deferred \
  --due-after 2027-01-31 --evidence "证据还没到位" --json

# 误判 reopen：只把 falsified 退回 pending，不直接改 supported
qmemory review thesis.valuation --decision reopen \
  --evidence "原始证据为坏数据" --note "重新复核" --json

# 复核队列（在现有 verify 之外统一视图）
qmemory review-queue --json

# 影响列表 / 手工收口
qmemory impact list --open --json
qmemory impact resolve 7 --status ignored --note "下游论点已独立重写"

# 审计报告：按节点/时间范围
qmemory report --key thesis.valuation --since 2026-01-01 --format md
qmemory report --since 2026-10-01 --format json > audit.json
qmemory report --since 2026-10-01 --redact --format md

# 新增/修订沿用现有 add / revise；新增可选 --confidence
qmemory add "..." --trigger "..." --as-of YYYY-MM-DD \
  --falsified-by "..." --confidence 0.7
# 默认把 pending asserts 迁到新版本；明确换命题才 --new-proposition
qmemory revise thesis.valuation --new-claim "..." \
  --new-proposition --note "换了命题" --json

# 边方向：重跑 link 视为确认存量边，写 forward；CLI 会打印确认句
qmemory link A B --rel supports --strength 3

# 旧命令兼容（内部转 review）
qmemory assert judge 12 false --note "..."
```

`--json` 输出稳定 schema，至少含 `ok`、`data`、`error{code,message}`；DSH 工具只依赖该 JSON，不解析人类文本。

**边界口径（QM-R08-72）**：

- `review --key K --assert N`：assert 不存在 → `assert_not_found`；assert.key 非空且不等于 K → `assert_key_mismatch`；assert.key 为空 → 在同一事务里绑定为 K。
- `review` 未知 key → `unknown_key`；不存在的 review → `review_not_found`。
- `request_id` 为空串/空白 → 归一化为 NULL；只有非空 request_id 才走幂等（见 §6.5）。
- `report --since/--until` **只过滤活动审计流**：`reviews.created_at`、`asserts.judged_at`、`impacts.created_at`、`uses.used_at`、`nodes.created_at/updated_at`；`nodes.as_of` 是知识时效，另用 `--as-of` 过滤，两者不混用。通过 `--key`/`--scope` 限定节点范围，范围外节点不得进入报告（A9）。

### 7.2 DSH 工具契约

> 0.6.0 默认 `writePolicy=ask`：写工具需 DSH 工具审批；审批不可用/被拒时返回 `approval_unavailable`/`denied`，不写库。  
> `writePolicy=direct` 仅作为显式 opt-in（单用户本地）；默认不开启。读取与 `use` 反馈不需审批。

| 工具 | 读/写 | 审批 | 输入 | 返回 |
|---|---|---|---|---|
| `qmemory_search` | 读 | 否 | `query`, `k?`, `scopes?` | 命中 key/claim/verdict/falsifier/due/score/via |
| `qmemory_get` | 读 | 否 | `key` | 节点、边、asserts、最近 reviews、impacts |
| `qmemory_review_queue` | 读 | 否 | `today?` | 到期/过期/open impacts 分组 |
| `qmemory_add` | 写 | 是 | `claim`, `kind?`, `as_of`, `falsified_by`, `trigger?`, `body?`, `confidence?` | 新 key（缺必填直接失败） |
| `qmemory_review` | 写 | 是 | `key`, `decision`（含 reopen）, `evidence`, `assert_id?`, `due_after?`, `note?`, `confidence_after?` | review id、verdict、受影响节点 |
| `qmemory_revise` | 写 | 是 | `key`, `new_claim`, `as_of`, `falsified_by`, `note?`, `new_proposition?` | 新 key、旧版本 superseded、影响的节点 |
| `qmemory_use` | 反馈 | 否 | `key`, `outcome`, `right?`, `purpose?` | use id（只写 uses，不改 verdict） |
| `qmemory_audit` | 读 | 否 | — | 现有 audit findings + open impact 计数 |
| `qmemory_report` | 读 | 否 | `key?`, `since?`, `until?`, `as_of?`, `format?`, `redact?` | Markdown/JSON（只读，不写） |

实现要求：

- 工具使用 `child_process.spawn` 异步执行 `python -m qmemory ... --json`，`windowsHide`，无 shell 拼接；每个工具独立超时（默认 8s，可配置），失败返回结构化错误，不阻塞 Host 事件循环。
- 工具注册遵循 DSH `ctx.tools`；写工具的审批走 DSH 工具执行前 ask（`tools/pre-execute` 或等价机制）。具体 API 由实现评审确认。
- **模型不能直接调用 `qmemory_review` 绕过审批**；审批策略在 Host 侧强制，不依赖系统提示。
- `qmemory_add/review/revise` 缺必填字段、未知 key、assert 不匹配时返回稳定错误码，不做部分写入。
- `qmemory_use` 是模型反馈，不改变 verdict；可自动执行，但必须写 `uses` 并带 evidence/source（actor=model 可选字段）。
- 工具在只读会话中只暴露读工具；写工具返回权限错误。

### 7.3 注入结构化 metadata + 记忆条

在现有 `agent.inject` 的 qMemory 消息上保留 `source.kind=qmemory`（避免 pending steering 气泡），并增加结构化字段（不进入用户气泡正文）：

```json
{
  "source": {
    "kind": "qmemory",
    "form": "recall",
    "version": 1,
    "refs": [
      {"key": "thesis.valuation", "claim": "…", "verdict": "pending", "due": "2026-12-31", "score": 0.67}
    ],
    "due": [
      {"assert_id": 12, "key": "thesis.valuation", "text": "…", "due": "2026-12-31"}
    ],
    "impacts": [
      {"id": 7, "target_key": "thesis.position", "reason": "falsified"}
    ]
  }
}
```

- `qmemory gate` 的文本仍受 900 字预算；metadata 不占对话正文预算。
- `qmemory gate` 追加 review digest（到期数量/impact 数量）；完整条目由 `qmemory_review_queue` 工具提供。
- Client 半壳读取 source metadata，在回复尾部的 list slot（优先 `conversation.chat.turnTail`，以实际 slot 检查为准）渲染**紧凑记忆条**：
  - 默认 `showTurnBar="actionable"`：仅当 `due` 或 `impacts` 非空时显示“待复核 N · 受影响 M”，否则不显示；
  - `always` / `off` 可配置；
  - 点击展开显示 key/verdict/due；不恢复原始注入气泡。
- 原有 `client.js` 的 `exclusive` 隐藏定义继续保留，兼容历史 `source.kind=user` 注入；子进程失败提示仍使用 `user` 来源，保持可见。

### 7.4 配置（Host 插件）

| 键 | 默认 | 说明 |
|---|---|---|
| `reviewDigest` | `true` | gate/brief 附带结构化 due/impact metadata |
| `showTurnBar` | `actionable` | `actionable` / `always` / `off`（Client 侧读取 metadata） |
| `writePolicy` | `ask` | `ask` / `direct`；仅控制 DSH 写工具审批 |
| `impactDepth` | `2` | 1–3，默认 2 |
| `reportMaxRows` | `500` | report/queues 上限，防爆输出 |
| `toolTimeoutMs` | `8000` | 工具子进程超时（独立于 gate timeout） |

（0.6.0 不新增 provider/同步配置。）

### 7.5 导出/报告

- `qmemory report` 生成单文件 Markdown/JSON；报告字段至少包含：生成时间、范围、节点 claim/verdict/confidence、证伪条件、asserts、revisions（supersedes 链）、uses 汇总、**reviews/impacts 全正文**（decision/evidence/actor/时间/path/status）；`--redact` 用 `[REDACTED]` 替换 evidence 正文但保留 id/decision/timestamp（R08 第 10 问）。`--since/--until` 的列口径见 §7.1。
- `qmemory export` 的 per-node md 增加 `confidence` 字段（additive；import 忽略未知字段/兼容读回），并加 round-trip 测试；不把完整 review/impact 表塞进 md（report 负责审计视图）。
- `qmemory serve` 0.6.0 暂不新增强制 UI；其 /api 可在 0.7.0 接入 review/impact/report。不得在 0.6.0 给 admin 增加绕过审批的写 API。

---

## 8. DSH 实现与性能

- Host 插件拆分：`index.js`（生命周期/gate/brief） + `tools.js`（工具注册/审批） + `runner.js`（异步 spawn JSON） + `client.js`（记忆条/隐藏注入）。拆分仅为了可测试；不引入第三方依赖。
- Python 侧新增 `review.py`、`impact.py`、`report.py`；其余复用现有模块。
- **Gate 时序**：0.6.0 保持现有 `agent.inject` 注入时序，不改 gate 的同步实现；新增工具全部 async。同步 gate 的阻塞是已知技术债（见 §12 R-4），不得因为新增工具而扩大：0.6.0 提供 `gateTimeoutMs` 配置（默认不变 8000）并在超时/失败时降级为仅 warning/仅 log。
- 工具响应时间目标：读工具 P95 < 300ms（本地小库），写工具 P95 < 800ms（不含人工审批等待）；不满足时仍返回错误，不阻塞 UI。
- 工具写事务与 gate 互不争锁：gate 只读；工具写用 `BEGIN IMMEDIATE` + busy_timeout，超时返回稳定错误；gate 与工具不得在同一时刻写同一 DB。
- Client 记忆条在无 due/impact 时**不产生 DOM**（`actionable` 默认），避免变成新噪声。
- DSH 版本兼容：保持 `engines.dsh` 当前 0.4.0-rc.2 范围；工具审批/Client slot 的 API 通过当前安装的 DSH 源码验证后再实现。

---

## 9. 安全、隐私与审计

- 0.6.0 所有数据仍在本地 SQLite；不新增网络请求/遥测；不把证据文本发到任何 Provider。
- 写工具审批默认开启；模型无法通过 prompt 绕过 Host 审批。`writePolicy=direct` 必须显式配置，并在 README 标注风险。
- CLI/DSH 工具证据字符串只作为文本存储，不执行、不拼 SQL、不拼 shell。
- `audit.log` 追加 review/impact/report 事件（含 actor/requested_by/request_id），保持 prev/sha 链。
- 迁移前备份；报告不自动上传。多用户/权限模型不在 0.6.0（单机单用户），若未来加远程/共享，另立安全评审。
- DSH 工具不暴露 `delete`/直接 SQL；删除/废弃仍走现有命令，review/impact 不可物理删除。

---

## 10. 指标与基准

### 10.1 新增指标（`score.py`，公式写进 METRICS）

| 指标 | 口径 |
|---|---|
| `falsifier_coverage` | active judgment 节点中 `falsified_by` 非空且 `as_of` 非空的数量 / active judgment 节点数 |
| `review_on_time_rate` | `status ∈ {true,false}` 且 `due` 非空的 asserts 中，`judged_at[:10] <= due` 的比例；void 不计，原始 `asserts.due` 不被延期改写（R08 第 9 问） |
| `open_impact_count` | `impacts.status='open'` 的数量（越低越好；不是百分比） |
| `overdue_review_count` | `review_queue` 中 due/stale/open impacts 总数量（可按类型拆分） |

保留现有 7 指标与星图健康度；新增指标必须有独立单测和 `docs/METRICS.md` 说明。

### 10.2 判断账本回归场景

新增 `bench/ledger_cases.jsonl`（夹具）与运行脚本，至少覆盖：

1. falsified 节点 → 2 跳 supports 链 → 正确目标集合、depth、path；
2. contradicts 只 1 跳、不自动支持；
3. 重复 review/request_id → 幂等；
4. review 事务失败 → 无部分写入；
5. superceded 修订 → 下游 impacts；
6. legacy v2 迁移；
7. stale/due 队列排序。

这是**自有回归**，不是外部 benchmark；不宣称超过 Hindsight 的 LongMemEval。

---

## 11. 测试与验收

### 11.1 测试矩阵

- Python 单测：store schema v3/migration、review 状态机、impact BFS、幂等/事务回滚、report、指标。
- CLI 测试：review/equeue/impact/report、`--json` 稳定 schema、旧 `assert judge` 兼容。
- JS 测试：tools 注册、审批策略、异步 spawn/超时、source metadata、Client 记忆条、隐藏注入回归。
- 集成：当前 DSH 0.4.0-rc.2 上真实调用一次工具审批流程；插件重载后工具仍存在；不产生注入气泡。
- 回归：现有 153 Python + 12 JS 测试 + bench 36/hard 10 不得下降；如收紧 verdict 状态机影响旧测试，必须逐条记录。

### 11.2 验收（建议写进审计 checklist）

| ID | 条件 |
|---|---|
| A1 | 缺 `as_of` 或 `falsified_by` 的 add 必须报错；审批被拒时 DB 不改变 |
| A2 | `review false` 原子：review 记录、assert=false、node.verdict=falsified、impacts 全部存在或全部不存在 |
| A3 | 同一 `request_id` 重试返回同一 review，不产生重复 impacts |
| A4 | impact 按 whitelist/方向/深度计算；fixture 的期望集合与 path 完全匹配 |
| A5 | 复核 target（supported/falsified/void）后其 open impacts 收口；inconclusive/deferred 不收口 |
| A6 | v2 库迁移成功、备份存在、旧行 count 一致；旧 CLI 回归 |
| A7 | DSH `tools` 列表含约定工具；写工具必须审批；审批不可用/拒绝时无副作用 |
| A8 | 无 due/impact 时记忆条不渲染；有 due/impact 时显示正确计数；正常注入气泡仍隐藏 |
| A9 | 报告在 key/时间范围筛选下内容完整，**不泄露**未选范围节点 |
| A10 | 新指标公式与样例可复算；现有 bench 不退化 |
| A11 | 关闭插件/失败时仍保留现有 warning 可见，不静默丢注入 |
| A12 | 0.6.0 文档与状态机一致；`DESIGN`、`METRICS`、`README` 更新 |
| A13 | 同一 (source,target,reason) 连续两次 falsified 只保留一条 open impact；已关闭后可再生成新 open 行；fp 不含 source_ref |
| A14 | inconclusive/deferred/reopen 不改写 `asserts.due`；队列用最新 `reviews.due_after`；on-time 始终用原始 due |
| A15 | 无 assert 的 stale 节点可 deferred（节点级 due_after）；到期前不出队列，到期后重新出现；不偷偷建 assert |
| A16 | readonly 打开 v2 库报 `SchemaUpgradeRequired`（不是 `no such column`）；可写 open 完成迁移后正常读；admin 启动有可见提示 |
| A17 | legacy 边不参与自动传播；新 link 写 forward 并打印确认句；`audit` 列出 legacy-edge-direction；README/DESIGN/METRICS 有方向定义 |
| A18 | key/assert 不匹配、assert/key 不存在、空 request_id、report 时间列与范围外节点均有确定行为 |
| A19 | `reopen`：falsified→pending，要求 evidence+note；不能直接改 supported；assert false→pending；旧记录保留 |
| A20 | revise 默认把 pending asserts 迁到新 key 并写 migrated_from；`--new-proposition` 才 void；旧 true/false 保留 |
| A21 | `get`/`report`/`export` 展示 confidence，且 confidence 不改变 brightness/检索排名 |
| A22 | report 含 reviews/impacts 全正文；`--redact` 隐去 evidence；按 key/time/as_of 过滤不泄露范围外节点 |
| A23 | 节点级与断言级 deferred 同时存在时：due_asserts 与 stale_nodes 用同一 max 排期口径；任一层有未来 due_after 都不会被另一层漏出 |
| A24 | reopen 旧 falsified：同事务把该 source 的 open falsified/contradicted impacts 置 ignored；revised impacts 不被误关；不再有虚高 open_impact_count |
| A25 | `edge_add` 重链存量边会更新 direction（legacy→forward）；upsert 测试覆盖；audit 清单随之清掉 |

---

## 12. 里程碑（0.6.0，单人估算）

| 阶段 | 内容 | 预计 |
|---|---|---|
| M0 | 本设计审计、数据模型/审批 API 确认 | 2–3 天 |
| M1 | schema v3 + store transaction + review/impact 核心 + CLI + 单测 | 1.5 周 |
| M2 | DSH tools（审批/异步）+ source metadata + Client 记忆条 | 1.5 周 |
| M3 | report + metrics + ledger 回归 + 旧 CLI 兼容 | 1 周 |
| M4 | 当前 DSH 集成验证、文档、0.6.0 发布候选 | 0.5 周 |

0.7.0（不在 0.6 验收）：投资论点/仓位/结果账本；结果校准；自动数据校验（行情/基本面）适配器；完整 DSH 判断台账页；时间轴/diff；embedding/MCP。

---

## 13. 风险管理与 R08 审计响应

### 13.1 风险

| ID | 风险 | 缓解 |
|---|---|---|
| R-1 | 现有 `edges` 的 supports/applies 方向未必一致，影响传播误报 | 迁移为 legacy；只对 forward 传播；audit 列 legacy 清单；link 打印确认句；默认 2 跳；人工收口 |
| R-2 | 收紧 falsified 终态会破坏旧 assert judge 用法 | 加 `reopen`（需 evidence+note）；`revise` 默认迁移 asserts；兼容层返回明确错误；测试和发布说明 |
| R-3 | 写工具审批频繁，用户嫌烦 | 默认 ask；读/use 不审批；0.7 提供一键 capture；`direct` opt-in |
| R-4 | gate 仍同步可能阻塞（现有技术债） | 0.6 不扩大；工具异步；单独 0.6.1 做时序验证；不在 0.6 承诺彻底解决 |
| R-5 | 影响传播过度标记 | 深度 2 + forward whitelist + 人工收口 + ledger fixture 误报指标 |
| R-6 | 模型通过直接 mode 自动改 verdict | 默认 ask，direct 显式配置；review actor/requested_by 审计；文档警告 |
| R-7 | 单机/单用户，无共享权限 | 0.6 明确支持边界；多用户另评审 |
| R-8 | metrics 样本小，可能被过度解读 | 标注为项目内回归；不用于“超过 Hindsight”的公开结论 |
| R-9 | DSH 工具审批/Client slot 的具体 API 未在实现前验证 | 先做 Host 侧 API spike；不满足时 `writePolicy=direct` + 显式警告 + 测试；不在无证据时宣称已兼容 |

### 13.2 R08（2026-12-31）审计响应

| 审计项 | 本稿修订位置 | 处理 |
|---|---|---|
| QM-67 impact 去重 | §5.2、§6.4、A13 | fp 去掉 source_ref；open 行部分唯一索引；关闭后允许新 open 行 |
| QM-68 改期污染到期链 | §5.2、§5.3、§6.2、§6.3、A14 | asserts.due 永不改写；排期只放 reviews.due_after；队列取最新 due_after；on-time 用原始 due |
| QM-69 stale 无 assert 走不通 | §6.2、§6.3、A15 | inconclusive/deferred 允许 assert_id=NULL + due_after；节点级排期到期前隐藏 |
| QM-70 readonly 迁移 | §5.4、A16 | readonly 先检查 schema_version；<3 抛 SchemaUpgradeRequired；admin 启动检测 |
| QM-71 边方向无落地 | §5.2、§6.4、§7.1、A17 | edges.direction：新边 forward、存量 legacy；legacy 不传播；audit 清单 + link 确认句 + 三处文档必须补 |
| QM-72 四个边界 | §5.3、§6.2、§6.5、§7.1、A18 | key/assert 不匹配、未知 key、空 request_id、report 时间列全部定义 |

同时吸收 R08 对原 §13.2 十问的意见：

- **reviews/impacts 与 asserts/findings 分开**：findings 是规则审计，impact 是依赖影响；不合表（§5.3）。
- **reopen**：falsified→pending 可显式重开，仍保留 review 记录；不直接跳到 supported（§6.1/§6.2、A19）。
- **revise 默认迁移 pending asserts**，只有 `--new-proposition` 才 void；`asserts.migrated_from` 记来源（§6.1、A20）。
- **confidence 在 get/report/export 展示**；不展示就整体后移 0.7（§5.3、§6.6、A21）。
- **同步 gate 单列 0.6.1**；工具异步且不与 gate 抢写锁（§8、R-4）。
- **review_on_time_rate 精确口径**：`judged_at[:10] <= due`；分母 status∈{true,false} 且 due 非空；void 不计（§10.1）。
- **report 含 reviews/impacts 全正文，`--redact` 隐去 evidence**（§7.5、A22）。

### 13.3 R09（2026-12-31）审计响应

| 审计项 | 本稿修订位置 | 处理 |
|---|---|---|
| QM-73 节点级/断言级排期互不掩盖 | §6.3、A23 | effective_due 取两层最新 due_after 的 max；stale 隐藏条件同时检查节点级与任一 pending assert 级 |
| QM-74 reopen 不回收 impacts | §6.2、§6.4、A24 | reopen 同事务把该 source 的 open falsified/contradicted impacts 置 ignored；revised 影响保留 |
| QM-75 edge_add upsert 不更新 direction | §6.4、A25 | `ON CONFLICT ... SET direction=excluded.direction`；link 显式传 direction；补 legacy→forward 测试 |

**R10 复审（2026-12-31 19:10）**：QM-73~75 均确认已修，本轮 **0 新发现**；设计阶段通过。仍未关的只剩 QM-31（有意保留的 0.3 设计选择）与 §13.4 的 4 条实现前待确认；0.6 尚未实现，16 维仍 7.25。

### 13.4 仍待实现前确认

1. DSH 0.4.0-rc.2 的写工具审批、Client slot/记忆条的实际 API 与超时行为（R-9）；不通过则实现前调整契约。
2. 存量 supports/applies/migrates 边的实际方向清单；先跑 audit 产物，再决定人工确认量。
3. 0.6.1 的 gate 异步时序验证；若无法保持“本轮可见”，接受继续同步但必须控制 timeout 与阻塞范围。
4. README/DESIGN/METRICS 的边方向语义与 0.6.0 文档同步必须在实现 PR 中完成（QM-71 的落地要求）。

---

## 14. 参考

- [Hindsight](https://github.com/hindsightai/hindsight) · [Hindsight DSH 集成](https://hindsight.ai/oss/blog/2026/08/14/deepseek-harness-persistent-memory) · [Hindsight 一年与 star 公告](https://hindsight.ai/oss/blog/2026/12/14/happy-birthday-hindsight)
- [dsh-mnemon](https://github.com/omdsh-dev/dsh-mnemon)
- [OpenViking](https://github.com/volcengine/OpenViking) · [DSH 集成](https://docs.openviking.ai/en/agents/dsh)
- [agentmemory](https://github.com/rohitg00/agentmemory) · [DSH 接入](https://github.com/rohitg00/agentmemory/blob/main/docs/dsh.md)
- 项目内：[COMPARISON.md](COMPARISON.md) · [DESIGN.md](DESIGN.md) · [METRICS.md](METRICS.md) · [../README.md](../README.md)
- 当前实现：`qmemory/core/store.py`（schema v2）、`verify.py`、`revise.py`、`audit.py`、`gate.py`、`qmemory/plugin/lib/index.js`、`qmemory/plugin/client.js`
- 投资模板：`templates/investing/seed.jsonl`
