# 0.5 提案：`qmemory serve` —— 本地管理台（网页配置 · 星图 · 记忆查询）

> **0.11/0.12 更新**：管理台已重做为深色星云界面，支持本机项目注册/切换、显式 shared/profile 共享、节点全貌抽屉、复核与来源证据直管；0.12 再补结果复盘页、节点抽屉结果段与「投研台账体检」；实现见 [`DESIGN_0.11.md`](DESIGN_0.11.md)、[`DESIGN_0.12.md`](DESIGN_0.12.md) 与 [`API.md`](API.md)。本文保留 0.5 的原始提案与历史判断。

> 回答：**能有**，且保持「0 第三方依赖」——用 Python 标准库 `http.server.ThreadingHTTPServer` 起一个只监听 `127.0.0.1` 的本地服务；
> 前端是内嵌的单页（原生 JS + SVG），把现有 `qmemory ui`（静态单文件星图，`core/ui.py`）升级成**能看能管**的 Web 控制台。
> 日期：2026-12-31 ｜ 前置：`docs/DESIGN_SCOPES.md`（0.3 多域）· `docs/DESIGN_SCOPES_PLUS.md`（0.4 harness + jobs）

---

## 0. 一句话

一条命令 `qmemory serve` → 浏览器打开 `http://127.0.0.1:8765/` → **总览 / 星图 / 检索 / 知识库 / 断言 / 涌现 / 审计 / 域与配置 / 定时任务 / 系统** 十个页签。
所有写操作都调**现有的 core 函数**（`revise.remember` / `feedback.use` / `verify.judge_assertion` / `emerge.accept` …），不新增第二套业务逻辑（避免审计的「两套口径」类问题）。
静态 `qmemory ui -o ui/index.html` 保留不动（零服务、可双击）。

---

## 1. 为什么它能涨分

| 维 | 现状（③/0.4 后） | 加了服务台 | 理由 |
|---|---:|---:|---|
| **13 可观测/UI** | 9.0 | **9.5** | 星图可点可改 + **回合记忆栏**（`/gate` 看上一轮 gate 注入/brief）+ stat 公式 + jobs 面板 —— 审计说 mnemon 最强就是这一项 |
| **14 安全/权限** | 8.0 | **8.5** | token、只绑 127.0.0.1、Host 校验（防 DNS rebinding）、写操作留痕、只读模式 |
| **1 架构/抽象** | 7.5 | **8.0** | 一层薄 `admin.py`（router + JSON API），与 `cli.py` 对称 |
| **16 简单/成本** | 8.0 | **7.5**（−0.5） | 多了一个服务，复杂度上升 —— 用「一条命令 + 0 依赖 + 可一键关」把它压住 |
| **合计** | 121.5 / 7.59 | **122.5 / 7.66** | （估算；基线已按 R03 QM-36 把 12 生态的 +1.0 打折为 +0.5） |

> 换句话说：**服务台能把「13 可观测」拉到 9.5（接近 mnemon 的 9 分线之上）**，同时把 14 安全再抬 0.5、1 架构 +0.5；
> 代价是 16 简单掉 0.5 —— 净 +1.0 总分（+0.06 均分）。

---

## 2. 启动方式 / CLI

```bash
qmemory serve                          # 默认 http://127.0.0.1:8765/ （端口占用自动 +1 重试）
qmemory serve --port 9000 --open       # 指定端口并自动开浏览器
qmemory serve --read-only              # 只读模式：所有非 GET/HEAD（含 PUT）→ 403；search 强制 record_shown=False
qmemory serve --scopes all             # 一次看多域（project + shared + profile + harness）
qmemory serve --db path/to/qMemory.db  # 只看某个库（沿用全局 --db）
```

- 启动时打印：`http://127.0.0.1:8765/  token=…`；token 优先级：`QMEMORY_ADMIN_TOKEN` 环境变量 > `.qmemory/admin_token` 文件（默认生成，`secrets.token_urlsafe(24)`）。
  **`--token` 不推荐**（会进 shell 历史 / 进程命令行，Windows 任务管理器可见，QM-50）；`chmod 600` 只在 POSIX 生效、Windows 不适用（文档注明）。
- **只绑 `127.0.0.1`**。要绑 `0.0.0.0` 必须显式 `--host 0.0.0.0 --i-understand-the-risk`（打印警告）。
- 服务是**前台进程**（Ctrl+C 退出）；也能被 `qmemory job tick` 之外的方式拉起 —— 这层不是必须的（不学隔壁的看门狗）。

---

## 3. 十个页签（信息架构）

```
┌──────────────────────────────────────────────────────────────────────────┐
│ qMemory 管理台   [总览][星图][检索][知识库][断言][涌现][审计][域与配置][任务][系统]  ● 运行中 │
├──────────────────────────────────────────────────────────────────────────┤
│ 总览 Dashboard                                                           │
│  ┌ 域卡 project:qmemory  ┐ ┌ 域卡 shared ┐ ┌ 域卡 profile ┐ ┌ 域卡 harness:dsh ┐│
│  │ 节点 36 · 边 41 · 健康 0.82 │ … │          │            │
│  └────────────────────┘ └───────────┘ └────────────┘ └───────────────┘│
│  到期断言 2 ｜ 今日候选 3 ｜ 最近 use：inv.pb accepted ↗ ｜ 审计 open 1 │
├──────────────────────────────────────────────────────────────────────────┤
│ 星图 Graph   [scope ▾ all] [kind ▾] [边类 ▾]  搜索 [___]                  │
│   ┌───────────────────────────────────────────┐   ┌ 节点详情 ─────────────┐│
│   │            （力导向 SVG · 点节点）           │   │ claim / as_of /      ││
│   │                                             │   │ falsified_by / 星等 / ││
│   └───────────────────────────────────────────┘   │ 边 · [use][revise]   ││
│                                                    └──────────────────────┘│
└──────────────────────────────────────────────────────────────────────────┘
```

| 页签 | 看什么 / 做什么 | 后端的 core 调用 |
|---|---|---|
| **总览** `/` | 各域节点/边/健康度卡片；到期断言数；最近 use / audit / gate | `store.counts` · `score.report` · `verify.due_assertions` |
| **星图** `/graph` | 力导向 SVG 星图（复用 `ui.py` 的布局与配色）：按 scope/kind/edge 过滤；悬停看 claim；**点节点 → 详情面板**（含 `use` / `revise` 按钮） | `graph.star_map` |
| **检索** `/search` | 搜索框 + `k` + scope 多选；结果给出**打分拆解** `text / edge / brightness / cosine`、`via`；一键 `use`（accepted/rejected） | `recall.recall` · `feedback.use` |
| **知识库** `/nodes` | 列表（key/claim/kind/stage/verdict/亮度/星等）+ 过滤（kind、stage、scope、verdict）；**新增**（as_of+falsified_by 必填，缺 → 表单报错）；**修订**（新 claim）；**断言** | `revise.remember` · `revise.revise` |
| **断言** `/asserts` | `pending / true / false / void` 列表，按 due 排序；`judge true|false`；`verify` 结果 | `verify.judge_assertion` · `verify.due_assertions` |
| **涌现** `/emerge` | 候选列表（tension / question / isolated）→ accept / dismiss | `emerge.scan` / `accept` / `dismiss` |
| **审计** `/audit` | findings 台账（rule/level/detail/status）；`audit run`；`waive` | `audit.run` · `store.finding_list` |
| **域与配置** `/scopes` | 四层域（profile/shared/**project**/harness）路径+计数；`config.json` 的 `weights / k / max_chars` 表单（带校验）；`scope.json`（域 id、开关层） | 读/写 `~/.qmemory/config.json`、`<repo>/.qmemory/scope.json` |
| **任务** `/jobs` | 0.4 的 jobs：`add / pause / run`、`runs` 日志、`fanout` 面板（配额/白名单） | `job.*`（0.4） |
| **系统** `/system` | 版本、DB 路径、schema 版本、bench 缓存结果；**export / import** 按钮；`--read-only` 状态 | `bench.run` · `export.export_markdown` |

---

## 4. JSON API（薄路由，一页一个面）

```
GET  /api/overview              → { scopes: [{id, kind, path, counts, health}], due, candidates, findings, last_uses }
GET  /api/graph?scope=&kind=    → 同 graph.star_map（节点/边/星座）
GET  /api/search?q=&k=&scopes=  → [{key,score,parts,via,claim,…}]   # R03 QM-46：只读语义 → 改 GET；只读模式强制 record_shown=False
GET  /api/nodes?scope=&kind=&stage=&verdict=  → 列表
GET  /api/node?key=<urlencoded> → 单节点 + 边                 # R03 QM-47：key 可能含 `/`（如 x/a），不做路径段
POST /api/add      {claim,key?,trigger,as_of,falsified_by,scope}   → remember()（缺必填 → 400）
POST /api/revise   {key,new_claim|note}
POST /api/use      {key,outcome}
POST /api/assert/judge {id,status}
POST /api/emerge/<id>/accept|dismiss
POST /api/audit/run        POST /api/audit/waive {fid}
GET  /api/config           PUT /api/config {weights,k,max_chars}
GET  /api/jobs  POST /api/jobs  POST /api/jobs/<id>/pause|run
GET  /api/system
```

- 路由 = `urllib.parse` + 一个 `dict` 分发；**无框架、无模板引擎**（`admin.html` 是一个 `str` 常量，与 `ui.py` 的 `TEMPLATE` 同法）。
- 每个 handler 只做「解析参数 → 调 core 函数 → **`graph.refresh`** → `json.dumps`」（R03 QM-48：CLI 的 `cmd_add/use/revise/assert judge/link` 后面都调 refresh，Web 漏了会亮度不更新）。
  **业务口径全在 core**，CLI 和 Web 共享同一份实现。
- **并发（R03 QM-44）**：`ThreadingHTTPServer` **每请求一条短连接**（读用 `mode=ro`、写用完即关）+ 写路径 `threading.Lock` + `PRAGMA busy_timeout`；**绝不**跨线程共享一个 `Store`（`sqlite3` 默认 `check_same_thread=True` 会抛 `ProgrammingError`）。
- 错误统一 `{error:"…", code:"…"}` + HTTP 400/403/404；写操作返回新的对象。

---

## 5. 安全（这是它能涨 14 分的地方）

| 威胁 | 对策 |
|---|---|
| 别的机器访问 | **默认只绑 127.0.0.1**；`--host 0.0.0.0` 需要 `--i-understand-the-risk` |
| CSRF / 恶意网页打本地端口 | 所有**非 GET/HEAD（含 PUT）**必须带 `X-QMemory-Token` 头（R03 QM-45：只写 POST 会漏 `PUT /api/config`）；token 比较用 `hmac.compare_digest` |
| DNS rebinding | 检查 `Host` 头 ∈ `{127.0.0.1:port, localhost:port}`；不匹配 → 403。**绑非 loopback 时**（R03 QM-52）：白名单追加被绑的那个 IP（或该模式下强制 token、声明 Host 校验仅 loopback 有效，避免把 `--host 0.0.0.0` 变死参） |
| XSS | 前端一律 `textContent` / 转义（复用 `ui.py` 的 `esc()`）；数据内联时 `</` → `<\/`（`ui.py` 已有） |
| 路径注入 | 只按 `key` 查 DB，不接受文件路径参数；导出按钮的 `--dir` 是固定名（`memory/`） |
| 误操作 | `--read-only` 模式；写操作前二次确认；`revise` 永不物理删（旧版 superseded）；`delete` 用墓碑 |
| 留痕 | `.qmemory/audit.log`（JSONL：ts / method / path / outcome / 耗时 + **prev_sha → sha 链**，R03 QM-51 统一命名与字段）——也正好是审计要的「独立审计台账」 |

---

## 6. 前端技术选型（最省的一条）

| 选项 | 做法 | 取舍 |
|---|---|---|
| **A. 原生 JS + SVG（选）** | 和 `ui.py` 同款：`<script id="data" type="application/json">` + 力导向 `layout()` + `draw()`；路由用 hash（`#/graph`） | 0 构建、0 依赖、一个 `str` 模板 |
| B. 引入 CDN 的 ECharts/D3 | 好看快 | ❌ 违背「0 依赖 / 离线可用」 |
| C. 装前端工具链 | React/Vite | ❌ 太重，且 repo 是纯 Python 项目 |

- 复用 `ui.py`：把 `star_map()` 的数据结构和 `layout/draw` 拆成可复用的函数（`ui.py` 已 196 行，抽 100 行给 `admin.py`）。
- 主题：亮色（和 `ui.py` 一致）还是暗色？—— **管理台用亮色**（信息密集、表格可读），落地页 `docs/index.html` 的暗色保持不动。
- 页面体积：目标 **< 80 KB**（一个 HTML + 内联 CSS/JS）。

---

## 7. 数据与多域

- `--scopes` 语义沿用 0.3：`project` 默认；`all` = `project + shared + profile + harness`；
  总览页**每域一张卡**，星图按 scope 上色；跨域合并检索用 0.3 的 RRF 合并（不是 `score×weight`）。
- 多域写操作：表单里带 `scope` 下拉；`profile / shared` 写操作按 0.3 的规则（显式确认）。
- 库打开（**R03 QM-43 修正**）：现行 `Store.__init__` 会跑 `_init_schema`（含 `INSERT OR IGNORE INTO meta`）——在 `mode=ro` 上**实测抛 `attempt to write a readonly database`**、且 `store.py` 没有 `readonly` 参数。
  0.5 必须先加 **`Store(path, readonly=True)`**：`sqlite3.connect('file:…?mode=ro', uri=True)`、跳过 `_init_schema` / WAL PRAGMA；写路径才用现在的 `Store`（可写）。
  每请求开短连接 + 写锁（见 §4 QM-44）。

---

## 8. 里程碑与测试

| 版本 | 内容 | 验收（新增 `tests/test_admin.py`，用 `urllib` 打线程里的服务） |
|---|---|---|
| **0.5.0** | `qmemory serve` + 总览 / 星图 / 检索 / 系统（只读为主） | 起服务 → `/api/overview` 200；`/api/search` 与 CLI 同结果；`--read-only` 下 POST 403 |
| **0.5.1** | 知识库写操作（add / revise / use）+ 断言 judge + 涌现 accept/dismiss | 无 as_of 的 add → 400；use 后 hits+1；judge false → verdict=falsified |
| **0.5.2** | 域与配置（`config.json` 表单）、审计页、jobs 页（0.4） | 改 weights 生效；`audit run` 有 finding；jobs pause 后 tick 不跑 |
| **0.5.3** | 回合记忆栏（`/gate` 看上一轮注入）+ 星图时间轴回放 | 读 `.qmemory/gate_last.json`；回放 as_of 时间轴 |

- 端口：测试里用 `port=0` 拿随机空闲端口；服务起在 `threading.Thread(daemon=True)`，用完 `shutdown()`。
- CI：沿用 `.github/workflows/ci.yml`（Python 3.11/3.12），不起外部端口 —— 只走 loopback。

---

## 9. 风险 / 不做什么

- **不做**：默认不开公网、不做用户账号体系、不做前后端分离构建、不引框架。
- **风险（R03 QM-49）**：Windows 上 `HTTPServer.allow_reuse_address` 默认 1 会让 `SO_REUSEADDR` 允许重复绑同一端口（端口占用检测失效）→ Windows 上 `allow_reuse_address=False`（或 `SO_EXCLUSIVEADDRUSE`），用 `OSError` 触发「端口 +1 重试（最多 20 次）」；别写死端口。
- **别把 `ui.py` 删了**：静态单文件（可双击/离线）是「简单」的卖点；`serve` 是增量。
- **别把 admin 写回搞成绕闸门**：所有写都必须过 core 的必填校验（as_of/falsified_by），web 层不许自己写 DB。

---

*2026-12-31 · 估算口径同 `audit_plan/SCORE_MAX_PLAN.md`（同一把 16 维尺）*
