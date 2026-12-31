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
| 2.2 量化评价（6 指标 + `qmemory bench` 一条命令） | `score.py` · `bench.py` · `bench/*.jsonl` | ✅ 0.1 |
| 2.3 验证闭环（falsified_by / as_of / assert / verify / stat） | `revise.remember`（必填）· `verify.py` | ✅ 0.1 |
| 2.4 可组合但不是 19 个包 | 一个包 `qmemory/`（内含 `core/` 与 `plugin/`，非多包） | ✅ 0.1 |
| 2.5 可观测（星图 + 台账） | `qmemory ui`（单文件 HTML）· `qmemory export`（memory/） | ✅ 0.1 |
| 2.6 可审计（R01–R12 的方法开源版） | `audit.py`（12 条规则 → findings 台账） | ✅ 0.5 |

---

## 3. 架构

```
qmemory/                    # 一个包（不拆 19 个子包）：core/ 放实现，plugin/ 放 DSH 插件
├── __init__.py             版本 + 公开 API re-export
├── __main__.py             python -m qmemory
├── core/                   核心实现（20 个模块）
│   ├── store.py    SQLite：nodes / edges / uses / asserts / candidates / findings / meta
│   ├── graph.py    星图：亮度 · 边权 · 星等 · 星座 · star_map
│   ├── recall.py   检索：词面(BM25 风格) + 边遍历 + 亮度 + 可选 embedding
│   ├── feedback.py 展示(shown) / 采用(use) / 判对错(judge) / 采用统计
│   ├── revise.py   remember（必填 as_of+falsified_by）/ revise / 冲突提醒
│   ├── verify.py   断言 / 到期 / 过期未复员
│   ├── emerge.py   涌现候选：tension / question / isolated
│   ├── score.py    7 指标 + 星图健康度 + 公式（METRICS）
│   ├── audit.py    审计台（12 规则，含 scope-mismatch / cross-scope-dupe）
│   ├── export.py   memory/ 导出 + 回灌（文件名带 key 短 hash）
│   ├── ui.py       单文件静态星图（SVG + 原生 JS，无外部依赖）
│   ├── gate.py     插件每轮注入：多域加权 RRF + 逐行 900 字；brief
│   ├── scopes.py   0.3 多域：profile / shared / project / harness
│   ├── jobs.py     0.4 jobs / fanout（不进 nodes）
│   ├── admin.py    0.5 qmemory serve 本地管理台
│   ├── trail.py    audit.log（sha 链）
│   ├── bench.py    benchmark：recall@k / MRR
│   ├── cli.py      命令行（ROOT 向上三级 = 项目根）
│   └── config.py / util.py
└── plugin/                 DSH 薄壳插件（随包分发）
    ├── cordis.patch.yml
    ├── package.json
    ├── lib/index.js
    ├── client.js            聊天视图隐藏注入气泡（exclusive 事件定义）
    ├── install.py
    ├── locale/              en / zh 展示文案
    ├── icon.svg             插件图标
    ├── docs/                DETAIL*.md + preview.svg
    └── README.md            插件配置与限制
```

**数据流**：CLI / 插件 → `store`（唯一真源）→ `graph.refresh` 把亮度/星等/边权写回 → `recall` / `score` / `audit` / `export` / `ui` 只读消费。

**为什么是「一张表 nodes + 一张表 edges」而不是多层**：

- 一条知识 = 一个 node（kind ∈ judgment / fact / entity / opinion / question），没有「atom→judgment→topic」的多级改名史
  （审计稿 §7「淘汰名还在」：新项目命名一次定死）。
- 关系 = 一条 edge（kind4 四类 + rel 具体关系 + strength + cross_validate + evidence）。
- 运行账（uses / asserts / candidates / findings）独立成表，方便审计与导出。

---

## 4. 机制：继承 Brain3.8X 的部分

| Brain3.8X 的机制 | qMemory 的对应 |
|---|---|
| 展示 ≠ 采用（shown / hits 分开） | `recall` 只 `shown+1`；`feedback.use` 才 `hits+1` |
| 字段权重 trigger 1.8 > title 1.5 > claim 1.0 > body 0.6 | `recall.FIELD_WEIGHTS`（每 query 词取最强字段，避免 title=claim 重复计分） |
| 写知识必填 `trigger`/claim 校验；证伪 + 时效三件套 | `revise.remember` 必填 `as_of` + `falsified_by`；逃生阀 `allow_missing` → `escape_flag=1` |
| `falsified_by` + `as_of` + `assert_check` | `verify.add_assertion / due_assertions / judge_assertion / stale_nodes` |
| 采用准确率 / 过期未复员 / 边密度 | `score.py` 6 指标 + 健康度 |
| revise 旧版降权不删 | 旧节点 `stage=superseded`（亮度 ×0.3）、新节点 `supersedes` |
| 冲突只提醒不自动改 | `revise.find_conflicts`（词面 Jaccard ≥ 0.55） |
| 五条回路（shown→use→revise→link→emerge） | `feedback` / `revise` / `store.edge_add` / `emerge` |
| 注入三层上限、每轮一条规则 | `gate.turn`（≤900 字）/ `gate.brief`（≤500 字） |
| 插件 `sessionEnabled` 读 AGENTS.md 开关 | `qmemory/plugin/lib/index.js`（读 `<!-- qMemory:on -->`） |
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
| **0.5** | `qmemory serve` 管理台（只绑 127.0.0.1 + token + 只读模式）· `qmemory last` · `audit.log` sha 链 · 151 个单测 | ✅ 已落地 |
| 0.6 | 星等/衰减时间轴回放 · `qmemory diff` 快照 · embedding provider 接口 · PyPI / MCP 适配 | 待做 |

发布物：`pip install -e .` 得到 `qmemory` 命令；`python -m qmemory` 亦可。

---

## 7. 风险与注意

- **别把展示当采用**：`recall` 记 `shown`；`use` 才记 `hits` —— 这是整个反馈信号的根。
- **别让 brightness 变成常量**：`audit` 的 `brightness-flat` / `strength-flat` 会在没有区分度时报警。
- **别绕过 `remember`**：直接 `node_put` 不会强制 `as_of/falsified_by`（`audit` 会报 `missing-falsified`）。
- **导出目录不要当唯一数据**：`.qmemory/qMemory.db` 才是真源；删了 `memory/` 用 `qmemory export` 重建。
