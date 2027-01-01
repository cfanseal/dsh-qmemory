# dsh-qMemory 设计（规划稿）

> 依据：2026-12-30《dsh-qMemory 开源设计方案（审计建议稿）》+ DSH Brain3.8X 的记忆机制（展示≠采用 / 验证闭环 / 五条回路）。
> 本文回答三件事：**为什么这样切、怎么落地、现在到哪一步**。

---

## 0. 一句话

**不跟 mnemon 拼管道（抽象 / 分层 / 同步 / 生态），只做三件它没有成套做的事：**
**① 知识星图（可推演） ② 量化评价（一切可量） ③ 验证闭环（说得对不对）**。
定位：**「会自我校验、可量化的记忆星图」**，项目内本地优先，专注投研 / 学习 / 创意。

---

## 1. 边界（做 / 不做）

| | 做 | 不做 |
|---|---|---|
| 范围 | 本地优先（SQLite + 文件快照）、DSH 薄壳插件 | 云托管、多 Provider 抽象 |
| 记忆范围 | 按项目 / workspace 一份 DB | global 跨项目记忆、多机同步 |
| 用途 | 项目内记忆：投研 / 学习 / 创意 | 通用 agent 记忆大杂烩 |
| 依赖 | Python 标准库（0 第三方依赖） | 不为「多 Provider SDK」引入依赖 |

**对 agent 的依赖只有一个开关**：`AGENTS.md` 里的 `<!-- qMemory:on -->`（qMemory 独立开关；插件名换了只改这里一处）。

---

## 2. 六件差异化 → 落地映射

| 建议稿 §2 | 落地在 | 状态 |
|---|---|---|
| 2.1 知识星图（节点亮度/星等、边 4 类、星座、涌现候选） | `graph.py`（亮度/边权/星座/star_map）· `emerge.py` · `ui.py` | ✅ 0.1 |
| 2.2 量化评价（指标 + `qmemory bench` 一条命令） | `score.py`（16 指标）· `bench.py` · `bench/*.jsonl` | ✅ 0.7 |
| 2.3 验证闭环（falsified_by / as_of / assert / verify / stat） | `revise.remember`（必填）· `verify.py` | ✅ 0.1 |
| 2.4 可组合但不是 19 个包 | 一个包 `qmemory/`（内含 `core/` 与 `plugin/`，非多包） | ✅ 0.1 |
| 2.5 可观测（星图 + 台账） | `qmemory ui`（单文件 HTML）· `qmemory export`（memory/） | ✅ 0.1 |
| 2.6 可审计（R01–R12 的方法开源版） | `audit.py`（13 条规则 → findings 台账）· `report.py` | ✅ 0.6 |

---

## 3. 架构

```
qmemory/                    # 一个包（不拆 19 个子包）：core/ 放实现，plugin/ 放 DSH 插件
├── __init__.py             版本 + 公开 API re-export
├── __main__.py             python -m qmemory
├── core/                   核心实现（34 个模块）
│   ├── store.py    SQLite v6：nodes / edges / uses / asserts / candidates / findings / reviews / impacts / sources / evidence / outcomes / meta
│   ├── graph.py    星图：亮度 · 边权 · 星等 · 星座 · star_map
│   ├── recall.py   检索：词面(BM25 风格) + 边遍历 + 亮度 + 可选 embedding
│   ├── feedback.py 展示(shown) / 采用(use) / 判对错(judge) / 采用统计
│   ├── revise.py   remember（必填 as_of+falsified_by）/ revise / 冲突提醒
│   ├── verify.py   断言 / 到期 / 过期未复员
│   ├── review.py   0.6 review 状态机 / review_queue
│   ├── impact.py   0.6 forward 影响传播 / fp 去重 / 收口
│   ├── report.py   0.6 审计报告（md/json/redact）
│   ├── calibration.py 0.7 置信度校准（Brier/ECE）
│   ├── archive.py  0.7 归档/恢复/软删除
│   ├── ledger_ui.py 0.7 判断台账离线页
│   ├── mcp.py        0.8 MCP stdio 服务
│   ├── bundle.py     0.8 可移植备份 bundle
│   ├── sync.py       0.9 最小在线同步
│   ├── embeddings.py 0.9.1 可插拔本地 embedding provider
│   ├── views.py      0.9.3 Source / RRFStrategy / token budget
│   ├── ingest.py     0.10 sources/evidence JSONL 批量摄取
│   ├── sdk.py        0.11 公开 QMemory SDK
│   ├── console_ui.py 0.11 深色星云管理台模板
│   ├── emerge.py   涌现候选：tension / question / isolated
│   ├── score.py    16 指标 + 星图健康度 + 公式（METRICS）
│   ├── audit.py    审计台（13 规则，含 legacy-edge-direction）
│   ├── export.py   memory/ 导出 + 回灌（文件名带 key 短 hash）
│   ├── ui.py       单文件静态星图（SVG + 原生 JS，无外部依赖）
│   ├── gate.py     插件每轮注入：多域加权 RRF + 逐行 900 字；brief
│   ├── scopes.py   0.3 多域：profile / shared / project / harness
│   ├── jobs.py     0.4 jobs / fanout（不进 nodes）
│   ├── admin.py    0.5/0.11 qmemory serve：空间切换 / 节点全貌 / 写入 API
│   ├── trail.py    audit.log（sha 链）
│   ├── bench.py    benchmark：recall@k / MRR
│   ├── cli.py      命令行（ROOT 向上三级 = 项目根）
│   └── config.py / util.py
└── plugin/                 DSH 薄壳插件（随包分发）
    ├── cordis.patch.yml
    ├── package.json
    ├── lib/index.js / runner.js / tools.js
    ├── client.js            exclusive 隐藏注入 + 紧凑记忆条
    ├── install.py
    ├── locale/              en / zh 展示文案
    ├── icon.svg             插件图标
    ├── docs/                DETAIL*.md + preview.svg
    └── README.md            插件配置与限制
```

**数据流**：CLI / DSH tools → `store`（唯一真源；review/impact 写事务）→ `graph.refresh` 把亮度/星等/边权写回 → `recall` / `score` / `audit` / `report` / `export` / `ui` 只读消费。

**为什么是「一张表 nodes + 一张表 edges」而不是多层**：

- 一条知识 = 一个 node（kind ∈ judgment / fact / entity / opinion / question），没有「atom→judgment→topic」的多级改名史
  （审计稿 §7「淘汰名还在」：新项目命名一次定死）。
- 关系 = 一条 edge（kind4 四类 + rel 具体关系 + strength + cross_validate + evidence）。
- 运行账（uses / asserts / candidates / findings / reviews / impacts）独立成表，方便审计与导出。

---

## 4. 机制：继承 Brain3.8X 的部分

| Brain3.8X 的机制 | qMemory 的对应 |
|---|---|
| 展示 ≠ 采用（shown / hits 分开） | `recall` 只 `shown+1`；`feedback.use` 才 `hits+1` |
| 字段权重 trigger 1.8 > title 1.5 > claim 1.0 > body 0.6 | `recall.FIELD_WEIGHTS`（每 query 词取最强字段，避免 title=claim 重复计分） |
| 写知识必填 `trigger`/claim 校验；证伪 + 时效三件套 | `revise.remember` 必填 `as_of` + `falsified_by`；逃生阀 `allow_missing` → `escape_flag=1` |
| `falsified_by` + `as_of` + `assert_check` | `verify.add_assertion / due_assertions / stale_nodes`；0.6 起 verdict 变更转 `review` |
| 采用准确率 / 过期未复员 / 边密度 | `score.py` 16 指标 + 健康度 |
| revise 旧版降权不删 | 旧节点 `stage=superseded`（亮度 ×0.3）、新节点 `supersedes` |
| 冲突只提醒不自动改 | `revise.find_conflicts`（词面 Jaccard ≥ 0.55） |
| 五条回路（shown→use→revise→link→emerge） | `feedback` / `revise` / `store.edge_add` / `emerge` |
| 注入三层上限、每轮一条规则 | `gate.turn`（≤900 字）/ `gate.brief`（≤500 字） |
| 插件 `sessionEnabled` 读 AGENTS.md 开关 | `qmemory/plugin/lib/index.js`（读 `<!-- qMemory:on -->`）· `tools.js`（DSH tools/审批） |
| 审计抓过的三类坑 | `audit.py`：strength-flat（常量）/ missing-formula（两套口径）/ dangling-supersede（淘汰名还在） |

**没有照搬的**：多级 stage 迁移（raw→settled→node 的 promote/demote/retire 状态机）、`srch_post` 倒排表、
`users`/`outputs` 等业务表 —— 开源版只保留「一条知识 + 一条边 + 运行账」，一切可解释。

---

## 5. 关键决策记录

| # | 决策 | 理由 |
|---|---|---|
| D1 | **知识库纯 DB**，`memory/` 是导出视图 | 单一真源；导出可观察、可回灌（round-trip 测试守着） |
| D2 | 亮度 = 4 项加权 + stage 因子，`explain_brightness` 可拆 | 每个数字能点开看公式 + 计算时用的行（反对黑箱） |
| D3 | 边权 `rel_weight × min(strength/5,1) × cross_validate` | 建议稿 §5 ②；strength 过 5 封顶，避免堆分 |
| D4 | 检索主路径 = 词面 + 边遍历 + 亮度；embedding 仅补充 | 建议稿 §8-2；不传 embedder 则完全不启用 |
| D5 | 每 query 词取**最强字段**权重（不是字段相加） | 默认 `title=claim[:60]` 时相加会重复计分，trigger 最高权的语义会失效 |
| D6 | 涌现只落候选（fingerprint 幂等），`accept` 才成星 | 机器给候选，人负责确认；重复扫描不重开已处理的候选 |
| D7 | 审计 findings 用确定性 fid（rule+detail 的 sha1 前 12 位） | 重复运行幂等；不再复现的自动标 `fixed` |
| D8 | 插件只做「每轮 gate + 首轮 brief」，不实现 tick / 哨兵 / broker | 薄壳，无第三方依赖 |
| D9 | `escape` 列改名 `escape_flag` | SQLite 里 `ESCAPE` 是保留字（第一版 DDL 就撞上了） |
| D10 | benchmark 用自带 36 题 + 10 题 hard，脚本随仓库 | 可复跑；明确标注「自带回归基准，不是第三方评测」 |

---

## 6. 路线图与现状

| 版本 | 内容 | 状态 |
|---|---|---|
| **0.1** | 七张表 · recall · verify（三件套）· stat 6 指标 · audit · emerge · export/import · 静态星图 · **benchmark** · **plugin 薄壳** · 111 个单测 · CI | ✅ 已落地 |
| **0.2** | 独立会话开关 `<!-- qMemory:on -->` · 默认 DB `qMemory.db`（旧 `qmemory.db` 自动迁移） | ✅ 已落地 |
| **0.3** | 多域（profile/shared/project + harness）· 按项目路由 `gate --cwd` · 审计 52 条缺陷修复（相关度下限、edge 不掩种子、rel 0.7…） | ✅ 已落地 |
| **0.4** | harness 域（`QMEMORY_HARNESS`，白名单校验）· `jobs`（`job add/tick/log`，无 daemon）· `fanout` | ✅ 已落地 |
| **0.5** | `qmemory serve` 管理台（只绑 127.0.0.1 + token + 只读模式）· `qmemory last` · `audit.log` sha 链 | ✅ 已落地 |
| **0.6.0** | 可证伪判断台账：schema v3 / review 状态机 / impact 传播 / review queue / report / 9 个 DSH tools / 审批 / 记忆条 | ✅ 已落地 |
| **0.7.0** | schema v4 归档字段 · 置信度校准/Brier · archive/restore/soft-delete · 完整判断台账页 · ruff/mypy/wheel/CI | ✅ 已落地 |
| **0.8.0** | MCP stdio 服务（默认只读）· 可移植 bundle（SHA-256）· 平台接口起步 | ✅ 已落地 |
| **0.9.0** | 最小在线同步：HTTP + token + bundle + 显式 merge · `sync serve/push/pull/status` | ✅ 已落地 |
| **0.9.1** | 可插拔本地 embedding provider：`QMEMORY_EMBEDDER_CMD`、search/MCP/gate 接入、gate 失败回退 | ✅ 已落地 |
| **0.9.2** | 同步可选 TLS（服务端 cert/key、客户端 CA/insecure）· `trail verify/tail` | ✅ 已落地 |
| **0.9.3** | Source / RRFStrategy / 预算层；gate `--max-tokens` / `gateMaxTokens`、`approx_tokens` | ✅ 已落地 |
| **0.9.4** | 同步 push 乐观并发：`If-Match`/`If-None-Match` 冲突 409、`--force`；同步游标不入 bundle | ✅ 已落地 |
| **0.9.5** | DSH 人类命令 `/qmemory queue|report|ledger`；Host `commands` 服务注册、异步子进程 | ✅ 已落地 |
| **0.10.0** | 投研/学习证据层：schema v5 `sources`/`evidence`、CLI、JSONL 摄取、report/get/bundle 接入 | ✅ 已落地 |
| **0.10.1** | R12 修复：reopen 无 assert 重置 false 断言；delete 落库带 `deleted:` 标记；source/evidence 自然键部分 upsert；export/import 保留证据层 | ✅ 已落地 |
| **0.11.0** | 单机多项目：项目注册表、显式共享（带来源/证据）、公开 QMemory SDK、深色星云管理台、DB-only 迁移 | ✅ 已落地 |
| **0.11.1** | 管理台统一使用落地页星座 logo + favicon | ✅ 已落地 |
| **0.12.0** | 投研结果/复盘闭环：schema v6 `outcomes`、4 个证据/结果指标、结果页签/台账体检、`QMemoryClient`、检索缓存与大星图上限 | ✅ 已落地 |
| **0.12.1** | 星图交互修复：点空白/Esc/按钮清除高亮；节点拖拽 `fx/fy` 固定、边随拖动拉长 | ✅ 已落地 |
| **1.0.0** | 正式发布：包内脱敏 Demo SQL、`qmemory demo` 独立演示库、1.0 文档与 GitHub Pages 推广页 | ✅ 已落地 |
| 1.0 之后 | 文档/块/向量仓库 · lead engine · 星等/衰减时间轴回放 | 计划 |

发布物：`pip install -e .` 得到 `qmemory` 命令；`python -m qmemory` 亦可。

---

## 7. 风险与注意

- **别把展示当采用**：`recall` 记 `shown`；`use` 才记 `hits` —— 这是整个反馈信号的根。
- **别让 brightness 变成常量**：`audit` 的 `brightness-flat` / `strength-flat` 会在没有区分度时报警。
- **别绕过 `remember`**：直接 `node_put` 不会强制 `as_of/falsified_by`（`audit` 会报 `missing-falsified`）。
- **导出目录不要当唯一数据**：`.qmemory/qMemory.db` 才是真源；删了 `memory/` 用 `qmemory export` 重建。

---

## 8. 0.6 判断台账（可证伪、可复核、可追责）

0.6 的完整契约、审计响应与 A1–A25 验收见 [`DESIGN_JUDGMENT_LEDGER.md`](DESIGN_JUDGMENT_LEDGER.md)。实现要点：

- **schema v3**：`nodes.confidence`、`edges.direction`（新边 forward，存量 legacy）、`asserts.migrated_from`、`reviews`、`impacts`（`fp=sha1(source|target|reason)`，open 部分唯一）。v2 可写打开时先备份再迁移；只读打开旧库抛 `SchemaUpgradeRequired`。
- **review 是 verdict 唯一入口**：pending→supported/falsified；falsified→reopen→pending（evidence+note）；`inconclusive/deferred` 只写排期；`void` 只作废断言；superseded/retired 拒绝普通 review。旧 `assert judge` 有 key 的断言转调 review，且 true/false 必须带证据。0.10.1 起不指定 `--assert` 的 reopen 会把该节点所有 `false` 断言一并恢复为 `pending`（QM-76）。
- **排期不改原始 due**：`effective_due = max(最新断言级 due_after, 最新节点级 due_after)`，无则 `assert.due`；`review_on_time_rate` 始终用原始 due；stale 隐藏同时检查两层未来排期。
- **影响传播**：只走 forward 的 supports/applies/migrates 边（默认 2 跳）与 1 跳 contradicts；`falsified` 生成 falsified/contradicted impacts；`revise` 生成 revised impacts；target 被 supported/falsified/void 复核后自动收口；`reopen` 只收口该 source 的 falsified/contradicted。
- **revise**：默认把旧版本 pending asserts 迁移到新 key（写 `migrated_from`，due 保留）；只有 `--new-proposition` 才置 void；旧 true/false 保留。
- **接口**：CLI 新增 `review` / `review-queue` / `impact` / `report`；DSH Host 注册 9 个 tools，写工具默认 `writePolicy=ask`（Host 侧 `tools/pre-execute`），异步子进程；注入 source.metadata 供 Client 紧凑记忆条读取（`showTurnBar=actionable|always|off`，默认仅 due/impacts 非空时显示）。
- **指标**：新增 `falsifier_coverage` / `review_on_time_rate` / `open_impact_count` / `overdue_review_count`；`confidence` 不进入亮度/检索/排序。

---

## 9. 0.7 判断台账继续补全

0.7 的目标与验收清单在 [`DESIGN_0.7.md`](DESIGN_0.7.md)（阶段目标 8.6/10）：

- **置信度校准**：`calibration.report` 将 `confidence_after` 与最终 verdict 对齐，输出 Brier/ECE/分桶；无样本为 `None`。`score.METRICS` 增加 `confidence_brier`。
- **归档/软删除**：schema v4 的 `nodes.archived_at` / `archive_reason`；`archive`、`restore`、`delete` 三个 CLI；归档时 pending asserts 置 void，历史仍可查，不物理删除 reviews/impacts。0.10.1 起 delete 的 `archive_reason` 默认 `deleted`，带原因时为 `deleted: <reason>`，与 archive 可区分（QM-77）。
- **完整判断台账页**：`qmemory ledger -o ledger/index.html` 生成离线单文件；管理台 `/ledger` 实时只读；包含队列、节点、reviews、asserts、impacts、uses、修订链和校准摘要。
- **工程化**：ruff（高信号规则）、mypy、wheel 构建验证、CI 覆盖；运行时仍零第三方依赖。
- **仍未解决**：同步/多机和扩展/生态仍是 0.8 的工作；因此 8.6 尚未被审计确认，不能提前宣称。

## 10. 0.8 平台接口起步

- **MCP**：`qmemory mcp` 是标准库实现的 stdio JSON-RPC 服务；支持 initialize / tools/list / tools/call / ping。默认只读，写工具需 `--allow-write`；不依赖第三方 SDK。
- **bundle**：`qmemory bundle export/import` 是 JSON + SHA-256 的可移植备份；空库导入、非空默认拒绝、`--merge` 显式合并。它提供迁移/离线搬运的基础，但不是在线多机同步，也不加密。
- **8.6 仍缺**：真正的多机/CRDT 冲突合并（0.9 只做最小 LWW 同步）、Provider/SDK、完整 DSH 台账页、以及独立审计对 0.7/0.8/0.9 的复核。

## 11. 0.9 最小在线同步

- `qmemory sync serve` 只绑 `127.0.0.1`（跨机须显式改 host），Bearer token；`GET/PUT /v1/bundle/<name>` 传输 bundle；0.9.2 起可选 TLS（`--tls-cert/--tls-key`，客户端 `--cafile/--insecure`）；0.9.4 起 push 带 `If-Match` 乐观并发控制，远端变更返回 409，`--force` 才覆盖。
- 客户端 `push` / `pull` / `status`：pull 到非空本地库必须 `--merge`；push 默认检查本地同步游标与服务端 hash，冲突拒绝；只有显式 `--force` 才 LWW 覆盖，**仍不是 CRDT**。
- bundle SHA-256 校验；TLS 可选（不替代 token）；跨机部署仍需可信网络或隧道。
- 这为多机建立了第一条可用链路，但 8.6 仍需要 CRDT/冲突合并、Provider/SDK、DSH 完整台账页、独立审计确认。
- DSH Host 工具扩到 13 个：0.6 的 9 个 + `qmemory_calibration` / `qmemory_archive` / `qmemory_restore` / `qmemory_delete`；写工具审批边界不变，读工具不审批。
- 0.9.2：`qmemory trail verify` 可独立校验 `.qmemory/audit.log` 的 prev/sha 链（损坏返回 exit 1）；`trail tail` 查看最近事件。

## 12. 0.9.1 本地 embedding provider

- `QMEMORY_EMBEDDER_CMD` 指向本地命令；stdin 为文本，stdout 为 JSON 数字数组（或 `{"embedding":[...]}`），超时 `QMEMORY_EMBEDDER_TIMEOUT`（默认 8s）。
- 不依赖第三方 SDK、不走 shell；按 command+text 缓存。`search`（含多域）、MCP `qmemory_search`、gate 都接入；gate 在 provider 失败时自动回退到词面/边/亮度路径，不因外部 provider 失败丢失整轮注入。
- 这是 retrieval 的 provider 接口；benchmark 仍默认不使用外部 provider，避免改变自有回归口径。

## 13. 0.9.3 上下文 View 分层与 token 预算

- `views.py` 提供 `Source`（域→store）、`RRFStrategy`（多域加权 RRF）与 `estimate_tokens` / `fit_lines`；gate 改为通过它们取源与融合，格式化仍保留在 gate。
- gate 元数据新增 `approx_tokens` / `budget_chars` / `budget_tokens`；`qmemory gate --max-tokens N` 可按轻量估算裁剪正文行，但保留头、规则和 footer；DSH 插件用 `gateMaxTokens`（默认 0 关闭）。
- 这是估算，不是某家 tokenizer 的精确 token 数；用途是防止注入无限膨胀，不改变既有 900 字上限。

## 14. 0.9.5 DSH 会话命令

- Host 插件通过 `ctx.commands.register` 注册人类命令 `/qmemory`，不进入模型工具列表、不需要工具审批。
- 支持 `queue`（复核队列）、`report [--key K]`（Markdown 报告）、`ledger`（生成 `ledger/index.html`）。
- 命令走异步子进程并遵守 `timeoutMs`；在 DSH 插件内新增 Client/CLI 之外的第三种入口。

## 15. 0.10 投研/学习证据层

完整设计见 [`DESIGN_0.10.md`](DESIGN_0.10.md)。0.10.0 首块 + 0.10.1 R12 修复：

- schema v5：`sources`（来源元信息/等级/正文）与 `evidence`（node ↔ source，stance/quote/locator/weight）；
- `qmemory source add/list`、`qmemory evidence add/list`、`qmemory ingest FILE.jsonl`；
- report / ledger UI / `get --full` / MCP get 展示来源与证据；bundle 包含两表；
- 0.10.1：source / evidence 自然键 + 可变字段部分 upsert；export 节点 md 增加 `## 证据`，并写 `sources.jsonl` / `evidence.jsonl`，import 映射旧 source id 恢复两表（QM-78/QM-79）；
- **不自动改 verdict，不自动生成 lead**；documents/chunks/embeddings、lead engine、outcome/post-mortem 留到下一阶段。

## 16. 0.11 单机多项目与可视化

完整设计见 [`DESIGN_0.11.md`](DESIGN_0.11.md)，公开 API 见 [`API.md`](API.md)。

- 不再投入多机同步；历史 sync 命令保留兼容，不作为主线。
- `~/.qmemory/projects.db` 项目索引；项目仍各自独立 SQLite；`promote` 才显式复制到 shared/profile，并带来源/证据。
- `qmemory serve` 的新管理台直接读 DB：空间切换、星图、节点抽屉、复核、来源证据、项目共享、系统/API。
- `from qmemory import QMemory`：默认项目隔离，显式 `scopes` 跨域，`export_bundle` / `import_bundle` 做 DB-only 迁移。
- Markdown `export/import` 保留兼容；0.11 的管理/迁移主路径不再依赖它。

## 17. 0.12 结果闭环、成本与生态

完整设计见 [`DESIGN_0.12.md`](DESIGN_0.12.md)。

- schema v6：`outcomes` 表（node / horizon / evaluated_at / outcome / return / benchmark / alpha / drawdown / catalyst / note / source）。
- 指标新增 `evidence_coverage`、`outcome_coverage`、`outcome_hit_rate`、`outcome_avg_alpha`，总数到 16。
- CLI/SDK：`qmemory outcome add/list`、`QMemory.outcome_add/outcomes`、`QMemoryClient` 本地 HTTP SDK。
- UI：结果复盘页、节点抽屉结果段、投研台账体检、星图节点上限。
- 成本：`recall` 字段分词 LRU 缓存；管理台星图按亮度取前 400 节点并裁边，完整节点仍可查。

## 18. 1.0 公开 Demo 与正式发布

完整说明见 [`DEMO.md`](DEMO.md)。

- 包内新增 `qmemory/demo/`：`qmemory-demo.sql`（约 130KB）+ 版本常量 + 说明，随 wheel 分发；
- `qmemory demo` 默认加载到 `~/.qmemory/demo/demo.db`（可用 `QMEMORY_HOME` / `--db` 改），
  不注册到 `~/.qmemory/projects.db`，也不读写当前项目库；
- Demo 数据 = 74 条通用投研/方法条目（正文清空）+ 15 条 qMemory 平台/模板条目；
  共 89 节点、386 条边、3 次采用、1 条待复核断言；不伪造 sources/evidence/outcomes；
- 脱敏规则：排除实际持仓/账户/个人信息/私有链接/内部提示词，清除真实条目正文与边证据；
- 命令支持 `--reset` / `--prepare-only` / `--no-open` / `--read-only` / `--detach` /
  `--stop` / `--port` / `--host` / `--db`；
- 1.0.0 不新增 schema：仍是 v6；也不把 1.0 之后计划的 documents/chunks/向量仓库或
  lead engine 算作已交付。1.0.0 的里程碑是**可分发、可复现、可本地查看的公开 Demo 与文档**。
- `docs/demo/index.html` 是从 Demo 库生成的单文件静态控制台：内嵌真实 89 节点数据与
  只读 fetch shim，GitHub Pages 上无需后端即可切换页签、看星图、开节点抽屉。

## 19. 可选 Rust 热路径（实验）

- `rust/qmemory_fast/` 是独立的 PyO3 扩展（abi3-py311），提供与
  `util.tokenize` / `recall.text_scores` 等价的 `tokenize` 与 `text_scores`；
- `recall.py` 在 `QMEMORY_FAST=1` 且扩展可导入时切换，否则回退纯 Python；
- 扩展用 token 整数驻留和字段 token ID 缓存，避免热路径反复分配字符串；
- 1522 节点库：warm `text_scores` 约 **143ms → 34ms（4.2×）**，端到端
  `recall.recall` 约 **190ms → 95ms（2.0×）**；SQLite/浏览器星图不受影响；
- 默认安装仍是 0 第三方依赖、0 Rust；扩展不进主 wheel，构建说明见
  [`rust/qmemory_fast/README.md`](../rust/qmemory_fast/README.md)。
