# 0.4 提案：四层域 + harness 专属 + jobs（定时任务 / 派蜂）

> 回答：**不做「破 12 生态 / 破 11 同步」，靠这套能不能超过 mnemon（7.13）？——能。**
> 依据：`audit_plan/SCORE_MAX_PLAN.md` 的 ③ 档（31 条清零 + 0.3 多域 + 非边界短板）≈ **7.47** 已 > 7.13；
> 本文的 4 层域 + harness + jobs 再把它推到 **≈ 7.6**（不动 11/12）。
> 日期：2026-12-31 ｜ 前置：`docs/DESIGN_SCOPES.md`（0.3 三层域提案）

---

## 0. 一句话

- **能不能超**：✅ 能 —— ③ 档 7.47（119.5/160）已经超过 7.13（114/160），不需要破 11/12。
- **加这套值多少**：约 **+0.12 均分**（→ ≈7.59）——主要落在 `2 分层`、`12 生态（多 harness，打折）`、`3 注入`、`13 可观测`、`14 安全` 五个维度。
- **要付出**：`16 简单/成本` 会掉 0.5（复杂度上升）——所以必须先立「可一键关、0 依赖、无常驻进程」三条红线。
- **达不到的**：7.9（最高档）仍然要靠 11 同步 / 12 生态发布。**7.6 是「不做 11/12」的天花板附近。**

---

## 1. 先给数字：这套东西在 16 维里涨在哪

| 新能力 | 映射的评分维 | 效果 | 说明 |
|---|---|---|---|
| 跨项目管理 | `2 分层` `14 安全` | **已在 0.3 ③ 档计入**（7.47 里） | 0.3 的 project 域 + 路由 |
| 共享项目管理 | `2 分层` `14 安全` | 已在 0.3 | shared 域 |
| 个人记忆 | `2 分层` `14 安全` | 已在 0.3 | profile 域 |
| **harness 专属记忆** | `2 分层` +`12 生态` | **新增 +1.0**（+0.5 / +0.5） | **R03 QM-36 打折**：只交付了域名+环境变量，没 hook/SDK，12 的 +1.0 应留到 ④（PyPI/MCP） |
| **注入自动化（按项目 + 按 harness 自动路由/预算）** | `3 注入与预算` | 新增 +0.5 | 4 层注入顺序 + **逐行累加**截断到 900 字（QM-33） |
| **定时任务 + 派蜂（jobs / fanout）** | `13 可观测` `14 安全` | 新增 +1.0（+0.5 / +0.5） | 16 维里没有「调度」维 —— 只能借「Jobs 面板」和「配额/白名单」 |
| 复杂度上升 | `16 简单/成本` | **−0.5** | 一个包 / 0 依赖 / 单进程必须守住 |

**合计 Δ = +1.0 +0.5 +1.0 −0.5 = +2.0（总分 119.5 → 121.5，均分 7.47 → 7.59）。**（R03 修正后）

---

## 2. 四层域模型（在 0.3 的三层上 +1）

```
profile（人：偏好/身份/通用教训）         ~/.qmemory/profile.db           weight 0.4
shared （团队/领域：通识/踩坑/方法）       ~/.qmemory/shared.db            weight 0.6
project（项目：事实/判断/口径）            <repo>/.qmemory/qMemory.db      weight 1.0
harness（宿主：这个 harness 的用法与坑）   ~/.qmemory/harness/<id>.db      weight 0.9
                                          id 必须过 ^[a-z0-9._-]{1,32}$ + 解析后落在 harness/ 内（QM-34）
```

**为什么要单独的 harness 域**（而不是塞进 profile 或 shared）：

- 同一个「人」在 DSH / Claude Code / Codex / Cursor 里遇到的**工具名、注入格式、cwd 语义、权限**不一样 —— 这是**宿主知识**，跨项目复用，但不跨 harness；
- 例：`harness:dsh` = "`session.header.cwd` 可能为空 → 走 AGENTS.md 降级（QM-31）"；`harness:claude-code` = "hook 的 stdin 是 JSON"；`harness:codex` = "…"。
- 身份：`scope_key = harness:<id>`；`id ∈ {dsh, claude-code, codex, cursor, …}` 由环境变量 **`QMEMORY_HARNESS`** 给出（hook 里设）。
  **R03 QM-34 修正**：① **未显式给 `QMEMORY_HARNESS` 就不读 harness 域**（不能缺省 `dsh` —— 否则 Claude Code / Codex 上会把宿主知识写进 `harness:dsh` 污染一整个域）；
  ② `id` 必须匹配 `^[a-z0-9._-]{1,32}$` 且 `resolve()` 后断言在 `~/.qmemory/harness/` 内（`../../evil`、`C:/Windows/Temp/x`、空串一律拒）。
  `nodes.scope` 枚举从 3 值扩到 `profile | shared | project | harness:<id>`，`scope.json` / `audit.scope-mismatch` / `migrate-scope` 四处同步（QM-39）。

**注入顺序与预算**：`project → harness → shared → profile`；
每层 k 上限 `project 3 / harness 2 / shared 2 / profile 1`，
**R03 QM-33 实测**：4 层 8 行 = 953（短 key）~ 1012 字（真实 key）> 900，而 `gate.py:56` 是整串 `[:900]` 硬切 → 规则行被切半句、页脚整段丢。
修法：① `gate.py:56` 改成**逐行累加、放不下就 break**（换掉 `[:900]`）；② 4 层时各层 k 降为 `3/1/1/1`（总 6 行）或 claim 截 72 → ~56 字；③ 加测试「8 行注入 ≤900 且四层都在」。
行前缀：`[项] [宿] [摊] [我]`。

**查询归并的可比标尺（沿用 R02 的 QM-21 修正）**：不用 `score×weight`（各库 `_norm` 各自归一会使小库弱命中 ≈ 大库强命中），
改用 **加权 RRF（R03 QM-42 写死这一版）**：`score = Σ w_scope / (60 + rank_i)`；`w_project 1.0 / w_harness 0.9 / w_shared 0.6 / w_profile 0.4`，并附一个可复算的数例。

---

## 3. 注入自动化（按项目 + 按 harness 自动路由）

```
session → cwd → project 域（0.3 的 resolve_scopes）
session → QMEMORY_HARNESS → harness 域（**显式才读**；没给就不读，QM-34）
~/.qmemory/config.json → 开关哪些层、各层权重/k
```

- 插件 `index.js`：spawn `qmemory gate <q> --cwd <session cwd> --harness <id>`；
  `session.header.cwd` 缺失 → 走 0.3 的降级（读该 session 的 AGENTS.md）+ 只开 harness/shared/profile 层；
- `--scopes` 仍可临时关层（`--scopes project`）。
- 每层有独立 `shown` 记账（各自落库）。

---

## 4. jobs 子系统（定时任务 + 派蜂）

**原则：jobs 不是「记忆」**——不进 `nodes`（不污染星图/星等/指标口径），单独放 `.qmemory/jobs/`。

```
.qmemory/jobs/
├── jobs.jsonl        # 定义（add 的 append-only）
└── runs.jsonl        # 执行记录（ts / job / status / ms / detail）
```

CLI（全部 stdlib，无 daemon）：

```
qmemory job add "每日到期断言巡检" --when "daily 08:30" --do "verify" [--scope project:qmemory]
qmemory job add "每周刷新"        --when "weekly 09:00" --do "refresh"
qmemory job list | pause <id> | log <id> [--n 20]
qmemory job tick                   # 无状态：看 jobs.jsonl，到点且 (job, date) 未成功 → 跑（错过可补跑一次）
                                   # 触发点：插件的 session/event（**没有 60s tick**，QM-32）
qmemory job fanout --task "研究：<topic>" --targets 3 --budget 3/day
```

- **调度（R03 QM-32/38 修正）**：**不做常驻 daemon，也**没有** 60s tick** —— 插件只有 `session/event`（`index.js:223`；全文 `setInterval` 0 处），且 `DESIGN.md:114` D8 明写「不实现 tick / 哨兵 / broker」。
  所以 `job tick` 挂在 **`session/event` 的 user/message 上**（有消息才跑）：只取「due 且 `(job_id, date)` 未成功」的 job（按 `runs.jsonl` 去重），**错过可补跑一次**。
  文件锁：**拿到锁就跑、跑完释放；拿不到锁（别人持有）才跳过**（QM-37：原稿「无 lock 就跳过」写反了）。纯 stdlib `json` + 时间比较。
  真要「没消息也到点跑」→ 要改 D8 并指明用哪条宿主 API（本条留待 0.6，不在 0.4）。
- **派蜂（fanout / broker）**：`job fanout` 生成 `.qmemory/jobs/fanout/<id>.json`（任务、目标数、预算上限）→ 由**当前 harness** 的 agent API 去 spawn。
  **R03 QM-41 待证**：本仓库插件只用过 `ctx.agents.get`（`index.js:120-121`），`ctx.agents.create` **0 处**、无 DSH API 文档 → 标「待证」并给降级：
  `fanout` 先把 `.json` 落盘（人不带自动 spawn 也能用），自动 spawn 作为可选开关。
  子代理的**写回必须过三件套**（`as_of` + `falsified_by`），并走 `use` 记账；不接受裸写。
- **安全闸（可蹭 14 安全）**：每日配额（`llmPerDay` 风格）、`--dry-run`、预算超限停派、`fanout` 上限；`job` 只能跑白名单子命令（**`verify / refresh / bench / export / gate`**，QM-37：现无 `report` 这个子命令），不能跑任意 shell。
- **观测（可蹭 13 可观测）**：`qmemory ui` 加 Jobs 面板：到点/失败/耗时/预算消耗；`qmemory stat` 加 `jobs_success_rate`（**R03 QM-40**：必须同时进 `score.METRICS` + 写 `formula` + 改 README 指标表，否则 `audit.missing-formula` 会报）。
- **一键关**：`config.json → {"jobs": false}` 或 `--disable jobs`。

---

## 5. 分数估算（同一把尺，接 SCORE_MAX_PLAN 的 ③ 档）

| # | 维度 | ③ 后 | + 本文（0.4） | Δ |
|---|---|---:|---:|---:|
| 1 | 架构/抽象 | 7.5 | 7.5 | — |
| 2 | 分层 | 7.5 | 8.0 | +0.5 |
| 3 | 注入与预算 | 7.5 | 8.0 | +0.5 |
| 4 | 写入治理 | 8.0 | 8.0 | — |
| 5 | 检索召回 | 8.0 | 8.0 | — |
| 6 | 反馈信号 | 9.0 | 9.0 | — |
| 7 | 验证/证伪/时效 | 9.0 | 9.0 | — |
| 8 | 遗忘/归档 | 7.5 | 7.5 | — |
| 9 | 冲突/修订 | 7.0 | 7.0 | — |
| 10 | 溯源/审计 | 9.0 | 9.0 | — |
| 11 | 同步/多机 | 2.0 | 2.0 | — |
| 12 | 扩展/生态 | 4.5 | 5.0 | **+0.5**（多 harness，R03 QM-36 打折；+1.0 留到 ④） |
| 13 | 可观测/UI | 8.5 | 9.0 | +0.5（Jobs 面板） |
| 14 | 安全/权限 | 7.5 | 8.0 | +0.5（job 配额/白名单） |
| 15 | 工程化 | 8.5 | 8.5 | — |
| 16 | 简单/成本 | 8.5 | 8.0 | **−0.5**（复杂度） |
| | **总分 /160** | **119.5** | **121.5** | **+2.0** |
| | **均分** | **7.47** | **7.59** | **+0.12** |

**结论：7.59 > 7.13（mnemon）→ 第 1。** 且 11=2.0 / 12=5.0 都没「破边界」（没发 PyPI，也没做同步）。

> 如果想 7.9（`SCORE_MAX_PLAN` 的 ⑤ 档）：仍要 12→7（PyPI / MCP）和 11→6（sync）。本文这套是「不做 11/12」的天花板附近。
> 若把 `1 架构`（调度/派蜂抽成独立模块）做到 8.0、`2 分层` 8.5，可再 +0.06 → ≈7.66，但这是主观分，别硬凑。

---

## 6. 红线（这 4 条守住，才不会「加功能反而掉分」）

1. **0 第三方依赖**：jobs 用 stdlib（`json` / `time` / 文件锁），**不要 APScheduler / celery**；
2. **不做常驻进程**：调度挂在 `session/event`（**没有 60s tick**，QM-32）；`tick` 用 `(job, date)` 幂等、**拿到锁才跑**（拿不到才跳过）；
3. **jobs 不进星图**：`nodes` 只放知识；调度记录放 `jobs/runs.jsonl`（否则 6 指标/健康度被污染）；
4. **每个新子系统必须能一键关**，并写进 `config.json`；同时给 `--dry-run`。

---

## 7. 落地顺序（0.4 排期，建议）

| 版本 | 内容 | 验收 |
|---|---|---|
| 0.3.0 |（原提案）project / shared / profile + 路由（+ R02 三个坑修正）| **≈ 6.9**（R03 QM-35：7.47 是 ③ 之后，不是 0.3.0） |
| 0.3.x ③ | 回合记忆栏 / archive 冷层 / `private` 标记 / 独立审计台账 / JS 测试 / 不可变 View（SCORE_MAX_PLAN ③ 的 ~6 项） | 7.47 |
| 0.4.0 | + harness 域（`QMEMORY_HARNESS`，**显式才读 + id 校验**）+ 注入顺序（**逐行累加** ≤900）+ 加权 RRF 合并 | `test_scope.py` 四层；「A 项目不命中 B」；「harness 域只在本 harness 命中」；「8 行 ≤900」 |
| 0.4.1 | + `qmemory job add/list/tick/log`（stdlib，`(job,date)` 幂等，session/event 触发） | 同一 job 同一天只跑一次；错过补跑一次；越界不跑；`job` 只能跑白名单 |
| 0.4.2 | + `job fanout`（派蜂：配额/白名单/写回过三件套；`ctx.agents.create` 待证 + 落盘降级）+ UI Jobs 面板 + audit 规则 `job-orphan` | 派蜂不超过日配额；写回缺 as_of 被拒 |
| 0.4.3 | 文档 + README + bench + 新测试；发 0.4.0 | `pytest` 全绿、bench 不掉 |

---

*2026-12-31 · 依 `audit_plan/SCORE_MAX_PLAN.md` ③ 档的估算口径 —— 主观分估算，非审计复评*
