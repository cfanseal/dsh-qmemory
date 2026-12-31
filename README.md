# dsh-qMemory

**会自我校验、可量化的记忆星图** —— 面向「项目内记忆管理」的本地优先记忆层：投研 · 学习 · 创意。

`qmemory` · Python ≥ 3.11 · SQLite 单一真源 · **0 第三方依赖** · MIT · 作者 **quickstudy (Thomas Yang)**

> 🌐 项目主页：[`docs/index.html`](docs/index.html) —— 开启 GitHub Pages 后访问 <https://cfanseal.github.io/dsh-qmemory/>

| 验证 | 数值 |
|---|---|
| 单元测试 | **151 passed**（`pytest` / `python -m unittest discover -s tests`；含 JS 侧 `node --test` 12 条） |
| benchmark（36 题 / 36 条语料） | recall@1 **100%** · recall@3 **100%** · MRR **1.000** |
| benchmark hard（10 题 · 换说法） | recall@1 **90%** · recall@3 **100%** · MRR **0.950** |
| 运行时依赖 | **0**（仅 Python 标准库） |
| 数据位置 | 项目内 `.qmemory/qMemory.db`（不跨项目、不上云） |

> benchmark 是**自带的小型回归基准**（脚本 + 数据集都在仓库里，可复跑），不是第三方评测；
> 见 [`docs/BENCHMARK.md`](docs/BENCHMARK.md) 与 `bench/README.md`。

---

## 1. 为什么做它

多数「agent 记忆」项目在拼**管道**：多 Provider、抽象层、同步、生态。dsh-qMemory 不拼这些，
它只做三件很多项目**没有成套做**的事：

1. **知识星图（可推演）** —— 节点有亮度/星等，边有四类（语义 / 张力 / 待解 / 共现），一组连通节点 = 星座；每个数字都能点开看公式。
2. **量化评价（一切可量）** —— 7 个可复跑指标（6 核心 + 任务成功率）+ 星图健康度；每个指标自带口径公式，一条 `qmemory bench` 出表。
3. **验证闭环（说得对不对）** —— 写知识必填 `falsified_by`（什么证据会证伪它）+ `as_of`（时效）；到期断言要判；判 false → 节点 `verdict=falsified`。

**三条边界（做 / 不做）**

| | 做 | 不做 |
|---|---|---|
| 范围 | 本地优先（SQLite + 文件快照）、DSH 插件 | ❌ 云托管、多 Provider 抽象 |
| 记忆范围 | 按 workspace / 项目一份 DB | ❌ global 跨项目记忆、多机同步 |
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
qmemory stat                                             # 量化总览（每指标带口径）
qmemory export --dir memory                              # 导出可观察的 memory/ 目录
qmemory ui -o ui/index.html                              # 单文件静态星图
qmemory bench                                            # 跑 benchmark
```

完整演示（含连边 / 断言 / 涌现 / 星图）：

```bash
python examples/quickstart.py
```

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
       │  revise（新 claim │                 │ verify：断言到期 → 判 │
       │  → 新版本，旧版降权）│                 │ true/false → verdict │
       └─────────────────┘                 └────────────────────┘
                ▲                                    │
                └──── emerge（张力/待解/孤立 → 候选，人点头才成星）
```

- **展示 ≠ 采用**（继承自 DSH Brain3.8X）：`search` / `gate` 只加 `shown`；`use` 才加 `hits`（用一次 → 亮度↑）。
- **修订不删旧版**：`revise K --new-claim "…"` 生成新节点（`supersedes=K`），旧节点 `stage=superseded`（亮度 ×0.3）。
- **涌现有闸门**：张力边 / 无连接的 `question` / 亮而孤立 → 只落 `candidates`；`emerge accept|dismiss` 才算数。
- **验证闭环**：`assert add … --due` → `verify` → `assert judge <id> true|false`（false 回写 `verdict=falsified`）。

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

**星座** = 连通分量（≥3 个 active/settled 节点；共现边不参与连通）。

**检索** = 词面（BM25 风格：`trigger 1.8 > title 1.5 > claim 1.0 > body 0.6`）
+ 边遍历（1 跳 × 边权 × 0.5）+ 亮度 + 可选 embedding（只做补充召回）：

```
无 embedding：0.60·norm(text) + 0.25·norm(edge) + 0.15·brightness
有 embedding：0.50·norm(text) + 0.20·norm(edge) + 0.15·brightness + 0.15·cosine
```

---

## 5. 量化：7 个指标 + 星图健康度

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

**星图健康度** = `0.4×有效边占比 + 0.3×亮节点占比(brightness≥0.5) + 0.3×(1−过期未复员率)`

详见 [`docs/METRICS.md`](docs/METRICS.md)。

---

## 6. 存储模型（SQLite 一张库）

| 表 | 作用 | 关键列 |
|---|---|---|
| `nodes` | 知识节点 | key / kind / claim / body / trigger / stage / as_of / falsified_by / verdict / hits / shown / rejected / brightness / stars / supersedes / superseded_by |
| `edges` | 边 | a / b / rel / kind4 / strength / weight / cross_validate / evidence |
| `uses` | 采用明细 | key / used_at / outcome(accepted\|rejected) / right / judged_at |
| `asserts` | 到期断言 | group_name / text / key / due / status(pending\|true\|false\|void) / note |
| `candidates` | 涌现候选 | fp / kind(tension\|question\|isolated) / payload / status(open\|accepted\|dismissed) |
| `findings` | 审计发现 | fid / rule / level / detail / status(open\|fixed\|waived) |
| `meta` | 元信息 | schema_version / created_at |

**知识库纯 DB**：`memory/` 目录是 `qmemory export` 出来的观察视图（每节点一个 `.md` + `INDEX.md` + `_star_map.json`），
可用 `qmemory import` 回灌（只回灌知识字段，不回灌 hits/shown 这类运行账）。

---

## 7. CLI 速查

```
qmemory init                                          初始化项目记忆库
qmemory add "claim" --trigger "…" --as-of … --falsified-by "…"
qmemory get <key> [--json]
qmemory search "<query>" [-k 6] [--all] [--json]
qmemory use <key> --outcome accepted|rejected [--right true|false]
qmemory judge <use_id> right|wrong
qmemory link A B --rel supports [--kind4 …] [--strength 3] [--evidence "…"]
qmemory edges [--key K]
qmemory revise <key> --note "…" | --new-claim "…"
qmemory assert add "…" --due YYYY-MM-DD [--key K]
qmemory assert list [--due] ｜ assert judge <id> true|false
qmemory verify [--today …] [--ttl-days 90]
qmemory refresh                                       重算亮度/边权/星等
qmemory emerge [scan] ｜ emerge accept <id> ｜ emerge dismiss <id>
qmemory stat [--json]                                 量化总览（每指标带口径）
qmemory audit [run|list|waive <fid>]                  审计台
qmemory export --dir memory ｜ import --dir memory
qmemory ui -o ui/index.html                           静态星图
qmemory bench [--golden …] [--out docs/BENCHMARK.md]
qmemory gate "<本轮问题>" --cwd <会话目录> ｜ qmemory brief   （DSH 插件用；--cwd 按项目路由）
qmemory domains                                        四层域：project / shared / profile / harness
qmemory migrate-scope [--move]                         0.2→0.3：default→project（--move 搬 shared/profile 行）
qmemory last [--json]                                  回合记忆栏：上一轮 gate 注入了什么
qmemory job add "巡检" --when "daily 08:30" --do verify 定时任务（0.4；session/event 触发，无 daemon）
qmemory job list | tick [--dry] | log [--job ID] | pause <id> | resume <id>
qmemory job fanout "<任务>" --targets 3                派蜂请求落盘 .qmemory/jobs/fanout/
qmemory serve [--port 8765] [--read-only]              本地管理台（0.5；仅 127.0.0.1 + token）
```

**多域（0.3）**：`profile`（`~/.qmemory/profile.db`，个人）· `shared`（`~/.qmemory/shared.db`，团队）·
`project`（`<repo>/.qmemory/qMemory.db`）· `harness`（`~/.qmemory/harness/<id>.db`，由 `QMEMORY_HARNESS` 显式给才读）。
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
- 每轮 `user/message` → `python -m qmemory gate "<本轮问题>"` → 注入「回想 + 一条规则」（role=user、`source.kind=qmemory` 的自动消息）
- 聊天 UI：非 `user` 来源不进入待处理 steering 列表；`client.js` 再用 Conversation 的 `exclusive` 事件定义认领这些消息，**正常注入气泡不显示**；消息仍在会话日志与模型历史里，回放/fork 不受影响。子进程失败提示仍用 user 来源，仍然显示
- 会话首轮 → `python -m qmemory brief`（每会话每个本地日最多一次；注入成功后才按项目落 `.qmemory/brief_sent.json`）
- 日志 / brief 状态落**会话项目**的 `.qmemory/`（不再写进 profile 目录）；gate 节流按会话计，不跨会话互相抑制
- 子进程失败时在本会话注入一次性提示（同会话/命令/错误不重复），详细原因写项目日志
- 配置项（带默认值）：`enabled` · `gate` · `brief` · `inject` · `jobTick` · `gateEveryMs` · `jobTickMs` · `timeoutMs` · `root` · `python`；详见 [`qmemory/plugin/README.md`](qmemory/plugin/README.md)

```bash
# 方式 A：DSH 插件页 → Add plugin → 选 qmemory/plugin（推荐，link 安装）
# 方式 B：脚本装到 profile（会改写 root / python 为本机路径）
python qmemory/plugin/install.py --profile desktop
python qmemory/plugin/install.py --disable / --enable / --uninstall
```

本项目自己的 `AGENTS.md` 只有一行开关 + 四条纪律 + 命令表 —— **对 agent 的依赖只有一个开关**。

---

## 9. 与 dsh-mnemon 的对照

设计出发点是 2026-12-29 / 12-30 的内部审计稿（`dsh-mnemon 1.0.8`：16 维均分 7.6）：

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
│   ├── core/                   # ① 核心实现（20 个模块，六层：存储→星图→回路→量化→观察→入口）
│   │   ├── store.py            # SQLite 七张表 + CRUD（含 readonly 连接 / kind·端点校验）
│   │   ├── graph.py            # 亮度 / 边权 / 星等 / 星座 / star_map
│   │   ├── recall.py           # 词面 + 边遍历 + 亮度 + 可选 embedding（相关度下限 / scope 过滤）
│   │   ├── feedback.py         # shown / use / judge / 采用统计
│   │   ├── revise.py           # remember（必填三件套）/ revise / 冲突提醒
│   │   ├── verify.py           # 断言 / 到期 / 过期未复员
│   │   ├── emerge.py           # 涌现候选 scan / accept（有动作）/ dismiss
│   │   ├── score.py            # 7 指标 + 健康度 + 公式
│   │   ├── audit.py            # 审计台（12 条规则，含 scope-mismatch / cross-scope-dupe）
│   │   ├── export.py           # memory/ 导出 + 回灌（文件名带 key 短 hash）
│   │   ├── ui.py               # 单文件静态星图
│   │   ├── gate.py             # 插件每轮注入（多域加权 RRF）/ brief
│   │   ├── scopes.py           # 0.3 多域：profile / shared / project / harness
│   │   ├── jobs.py             # 0.4 jobs / fanout（不进 nodes）
│   │   ├── admin.py            # 0.5 qmemory serve 管理台
│   │   ├── trail.py            # 独立审计台账 audit.log（sha 链）
│   │   ├── bench.py            # benchmark
│   │   ├── cli.py              # qmemory 命令行
│   │   └── config.py / util.py
│   └── plugin/                 # ② DSH 薄壳插件（随包分发，不单独占顶层）
│       ├── cordis.patch.yml
│       ├── package.json
│       ├── lib/index.js
│       └── install.py
├── bench/                      # corpus.jsonl / golden.jsonl / golden_hard.jsonl（+ README）
├── tests/                      # 151 个单元测试（19 个 test_*.py + _base.py + README + js/，见 tests/README.md）
├── docs/                       # DESIGN / METRICS / COMPARISON / STRUCTURE / BENCHMARK / DESIGN_SCOPES · 推广页 index.html
├── templates/investing/        # 投研领域模板（可选）
├── examples/                   # quickstart.py / load_seed.py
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
- **0.5.1（当前）**：DSH 插件打磨 —— `engines.dsh` / 原生 Config schema、locale + 图标 + 详情页、项目级日志与 brief 状态、按会话节流、失败可见提示；Host 用 `source.kind=qmemory` 并配合 Client 半壳隐藏正常注入气泡（模型仍可见、回放不变）
- **0.6**：星等/衰减的时间轴回放、`qmemory diff` 快照对比、embedding provider 插件接口、PyPI / MCP 适配

---

## 开发与测试

```bash
python -m pytest -q                       # 151 passed
python -m unittest discover -s tests      # 同样 151 个（标准库，无第三方依赖）
python -m qmemory bench                   # 复跑 benchmark
```

CI：`.github/workflows/ci.yml`（Python 3.11 / 3.12 上跑 unittest + bench）。

## License

MIT © 2026 quickstudy (Thomas Yang)
