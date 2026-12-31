# 多域记忆方案：profile / shared / project（0.3 设计提案）

> 状态：**设计提案**（未实现）· 2026-12-31 · 对应 issue：注入的域隔离
> 关联：`docs/DESIGN.md`（六层架构）· `docs/STRUCTURE.md`（目录规划）· README §8（DSH 插件）

一句话：把 qMemory 从「一个项目一份库」升级成「**三层记忆域 + 按项目路由**」——
`project`（项目隔离，物理分库）· `shared`（跨项目共享）· `profile`（个人专属），
插件按**会话 cwd** 解析当前项目，只从这三个域里取「这一轮该想起的东西」，**别的项目的记忆永远读不到**。

---

## 1. 现状的问题（有据可查）

| # | 现状 | 证据 |
|---|---|---|
| P1 | 插件是 DSH 内核级：每个会话的每条 `user/message` 都会进 `index.js` 的钩子；只能靠 `sessionEnabled()` 读最近 `AGENTS.md` 里有没有 `<!-- qMemory:on -->` 来**反选**（60s 缓存） | `qmemory/plugin/lib/index.js` L41-72 / L223-236 |
| P2 | **注入的永远是同一个库**：`_run()` 的 `spawnSync(..., { cwd: ROOT })` 把 cwd 写死成插件配置的 root（qMemory 仓库）。别的项目就算自己的 `AGENTS.md` 带了开关，`qmemory gate` 的 `config.default_db_path()` 也只会向上找到 qMemory 的 `.qmemory/qMemory.db` | `index.js` L72-93（`cwd: ROOT`）；`core/config.py` L30-40 |
| P3 | `nodes.scope` 列**存在但不隔离**：`add` 写入 `scope`（默认 `"default"`），可 `recall()` 里 `store.node_list(stage=stage)` 不带 scope 过滤 → 同库里所有 scope 混在检索里 | `core/store.py` L33；`core/recall.py` L121-122 |
| P4 | `sessionEnabled()` 在拿不到 `cwd` 时 `return true`（fail-open）——单项目时是为了「别把框架自己关了」，做成全局插件后这会在没有 cwd 的会话里误开 | `index.js` L44 |
| P5 | 没有「个人 / 共享」两层的存放位置，所有知识只能落在某个项目的 `.qmemory/` 里 | — |

**结论**：要的是三件事——① 按项目路由（P2）、② 真隔离（P3）、③ 三层域（P5）；顺带把 P4 收紧成 fail-closed。

---

## 2. 目标与非目标

**目标**

- **G1 项目域隔离**：接入 A 项目的会话只可能读到 A 的 project 域；B 项目的东西在物理上就读不到。
- **G2 按项目注入**：每轮注入什么、注入多少，按当前会话所在项目配置；没接入的项目零动作（不 spawn）。
- **G3 三层域**：`profile`（个人专属，跨项目）· `shared`（跨项目共享）· `project`（项目隔离）。
- **G4 兼容 0.2**：现有 `.qmemory/qMemory.db` 不改结构就能升级；`--scope default` 仍是合法别名。
- **G5 可证明**：有测试与审计规则证明「A 项目读不到 B」与「profile 不落进 repo」。

**非目标（本版不做）**

- 云同步 / 多用户账号 / 服务端；
- 跨库的边（0.3 只支持同库内建边；跨域引用先写文本，0.4 再议）；
- 加密、多机同步、多 team 共享域（v0.3 只有一个 `shared`，可留扩展位）。

---

## 3. 三层域模型

| 域 | 回答什么 | 存放（建议） | 默认谁能写 | 谁能读 | 生命周期 |
|---|---|---|---|---|---|
| **profile** | 「我这个人」：偏好、身份、通用教训 | `~/.qmemory/profile.db`（用户级，**不进任何 repo**） | 本人显式（`--scope profile`） | 自己所有已接入项目 | 跨项目 |
| **shared** | 「这个团队/领域」：通识、踩坑、方法 | `~/.qmemory/shared.db`（或只读挂载的共享路径） | 显式 / `promote` | 所有已接入项目 | 跨项目 |
| **project** | 「这个项目」：事实、判断、术语、口径 | `<repo>/.qmemory/qMemory.db`（现有位置） | 默认写入 | **只有本项目会话** | 随项目 |

**命名**：`nodes.scope`（已存在）统一取值 `profile` / `shared` / `project`。
项目身份另放一个 `domain_id`（`<repo>/.qmemory/scope.json` 里的 `id`，缺省用目录名 + git remote hash 的短 hash），
展示为 `project:<domain_id>`。`--scope default` 保留为 `project` 的别名（向后兼容）。

---

## 4. 存储方案选型

| 方案 | 做法 | 优点 | 缺点 | 结论 |
|---|---|---|---|---|
| **A 分库（推荐）** | 每个域一份 SQLite（`profile.db` / `shared.db` / `<repo>/.qmemory/qMemory.db`），同 schema | **物理隔离**；profile 天然不进 repo；shared 可以只读挂载；`default_db_path` 逻辑不动 | 跨域检索要合并（Python 侧 `recall` 各跑各的再拼）；不能跨库建边（v0.3 不做） | ✅ 0.3 |
| B 单库 + `scope` 列过滤 | 一个中央库，所有 `node_list` / `recall` / `edge_list` 都带 `WHERE scope IN (...)` | 代码改动小、跨域边好做 | **漏一处过滤就泄漏**；profile 数据要跟所有项目一起放；多项目会话要共享一个库 | ❌ |
| C 一库全局 | 现在的用法 | 无 | 不存在项目隔离（正是要解决的问题） | ❌ |

> A 的「同 schema」意味着复用 `Store` 类，不新增表、不改列；每份 DB 的 `meta` 里写 `scope_kind`（`profile|shared|project`）与 `domain_id`。

---

## 5. 目录与配置文件

```
~/.qmemory/                          # 用户级（QMEMORY_HOME 可覆盖）
├── config.json                      # 注入预算 / 权重
├── profile.db                       # scope = profile
└── shared.db                        # scope = shared

<project>/.qmemory/
├── qMemory.db                       # scope = project（现有真源，已在 .gitignore）
└── scope.json                       # 域声明（新增）
```

`~/.qmemory/config.json`：

```json
{
  "version": 1,
  "inject": {
    "order": ["project", "shared", "profile"],
    "weights": { "project": 1.0, "shared": 0.6, "profile": 0.4 },
    "k":       { "project": 3,   "shared": 2,   "profile": 1 },
    "max_chars": 900
  }
}
```

`<project>/.qmemory/scope.json`（可选——没有就按默认：三层全开）：

```json
{ "id": "qmemory", "title": "dsh-qMemory 项目", "scopes": ["project", "shared", "profile"] }
```

> 项目可以关层：`"scopes": ["project"]` 即不读 shared / profile。

**⚠ 重要坑（现状要改）**：`config.default_db_path()` 现在是「从 cwd 向上找第一个 `.qmemory/` 目录」。一旦 `~/.qmemory/` 存在，
任何在 home 下、自己没有 `.qmemory/` 的项目都会被误判成「有项目库」（`~/.qmemory/qMemory.db`）。
0.3 的判定条件收紧为：**该目录里有 `scope.json` 或 `qMemory.db` 才算项目域**（用户级目录这两个都没有）。

---

## 6. 路由：一次 gate 怎么选域

```text
cwd = session.header.cwd
  └─ 向上找含 .qmemory/scope.json 或 .qmemory/qMemory.db 的目录  ──▶ 没有 → 不注入（不 spawn）
        └─ 有 → project_db = <root>/.qmemory/qMemory.db
             scopes = scope.json.scopes or ["project","shared","profile"]
             ──▶ 依次打开 [project_db, ~/.qmemory/shared.db, ~/.qmemory/profile.db]
```

伪代码：

```python
def resolve_scopes(cwd):
    root = _find_project_root(cwd)            # 向上最多 6 层，条件收紧见 §5
    if not root:
        return None                            # 不是「接入的项目」→ 零动作
    sc = _read_json(root / ".qmemory" / "scope.json") or {}
    order = sc.get("scopes") or ["project", "shared", "profile"]
    out = []
    if "project" in order:
        out.append(("project", root / ".qmemory" / "qMemory.db"))
    home = Path(os.environ.get("QMEMORY_HOME") or Path.home() / ".qmemory")
    if "shared" in order and (home / "shared.db").exists():
        out.append(("shared", home / "shared.db"))
    if "profile" in order and (home / "profile.db").exists():
        out.append(("profile", home / "profile.db"))
    return out                               # 空 list = 什么也不注入
```

### 6.1 插件侧改动（`qmemory/plugin/lib/index.js`）

| 改动 | 现在 | 0.3 |
|---|---|---|
| spawn 的 cwd | `cwd: ROOT`（插件配置的 root） | **`cwd: session.header.cwd`**（这一处就是项目隔离）
| gate 参数 | `["gate", q]` | `["gate", q, "--cwd", cwd]`（显式，避免 cwd 丢失）
| cwd 缺失 | `sessionEnabled` 返回 `true`（fail-open） | 返回 `false`（**fail-closed**）
| 缓存 | `_enCache` cwd→ok（60s） | 同左，另存 `domain`（cwd→`{scopes, project_root}`），避免每轮重复走目录
| 无开关的会话 | 已 return（不 spawn） | 保持；另加 `--quiet` 让"没有记忆库"的返回吞掉不注入空壳 |
| 环境变量 | — | `QMEMORY_HOME`（profile/shared 路径）透传给子进程 |

> 这是「最小可用」的一改：**只把 spawn 的 cwd 换成会话 cwd**，`default_db_path()` 就会找到那个项目自己的 `.qmemory/qMemory.db`，
> 立刻得到「按项目单独管理、不同项目不同注入」。profile / shared 是在此之上的第二层。

### 6.2 关于「全局插件还在持续工作」

DSH 的 `session/event` 钩子只能全局注册，插件代码**必然**每条消息都会被调到。能做到的是「被调到时**几乎零成本**」：

- `sessionEnabled` 已按 cwd 缓存 60s（一次 `existsSync`+`readFileSync`）；
- 没标记 → `return`，不 `spawn`、不写文件；
- 无 cwd → fail-closed（0.3 收紧）；
- （可选）在 `apply()` 时把「本机已接入项目清单」缓进内存，`session/event` 只用内存判断。

---

## 7. 检索合并与注入文案

每个域**各自**跑一次 `recall()`（同一套词面 + 边 + 亮度公式），再合并：

```
score' = score × weight[scope]          # 默认 project 1.0 / shared 0.6 / profile 0.4
每域最多 k 条                            # 默认 project 3 / shared 2 / profile 1
全部按 score' 排序 → 截断到 max_chars=900
同 key 跨库重名 → 显示为 scope:key
```

- `shown` 记在**被展示的那一份域**的库里（`record_shown=True` 每域各自记）。
- 注入行前加域标记，一眼可辨：

```
【qMemory 回想】估值位置怎么看
1. [项][judgment] inv.pb (0.82) PB 分位比绝对市净率更能刻画估值位置
2. [摊][rule] data.quota (0.66) 通联接口有日调用上限，批量前先估行数
3. [我][judgment] preference.answer (0.58) 回答先给结论再给依据
R12：判断错了别删：revise 出新版本（旧版 stage=superseded、亮度×0.3）
（记忆 项:36 · 摊:40 · 我:12 · 到期断言 2 · 记法：qmemory search / add / use / verify）
```

- **到期断言**：3 个域的 `due_assertions` 相加（只算 enabled 的域）。
- **brief**：多一行「域：项 36 / 摊 40 / 我 12」，其余 ≤500 字不变。
- 预算分配：`max_chars` 先给 project 保底（各域 k 上限已限死，超限就丢掉分数最低的）。

---

## 8. 写入与提升（promote）

| 操作 | 写到哪 | 说明 |
|---|---|---|
| `qmemory add ...`（无 `--scope`） | **project** | 默认只写本项目；不会污染 shared/profile |
| `qmemory add ... --scope profile` | profile.db | 需显式；`--scope shared` 同理 |
| `qmemory promote <key> --to shared` | 目标域新建一份 | 复制 `claim/trigger/tags/as_of/falsified_by`，同名同域幂等；`origin` 记 `project:<domain>:<key>` |
| 跨域边 | ❌ 0.3 不做 | 要引用就写文本（如 `见 shared:data.quota`）；0.4 再评估 |

---

## 9. CLI 变化（增量，不破坏现有用法）

```
qmemory init [--domain <id>]        # 初始化当前项目域；写 scope.json（--domain 可选）
qmemory domains                     # 列出：profile/shared/各项目域 —— 路径、节点数、最近亮节点
qmemory --scope profile  search "…" # 全局参数：project(默认) / shared / profile / all
qmemory search "…" --scopes project,shared,profile   # 或按层指定（等价于 gate 的合成）
qmemory gate "<q>" --cwd <dir>      # 新增 --cwd（插件用），不给则用当前 cwd
qmemory migrate-scope [--dry-run]   # 0.2→0.3：把老库里 scope='default' 归一成 'project'
qmemory stat --by-scope             # 分域计数
```

- `--db <path>` 语义不变（显式路径永远优先，测试不受影响）。
- `--scope default` → 归一为 `project`。

---

## 10. 隔离、安全与可证明

- **物理隔离**：A 项目的 `gate` 只打开 A 的库 + shared + profile；B 的 `.qmemory/qMemory.db` 根本不在列表里。
- **profile 不出户**：`~/.qmemory/profile.db` 不在任何 repo 内；`.gitignore` 的 `.qmemory/` / `*.db` 兜底。
- **敏感隔离**：`QMEMORY_HOME` 可指向别的目录（例如临时会话用 `QMEMORY_HOME=/tmp/qm-empty`）。
- **审计新增两规则**（`audit.py`，接现有 9 条规则之后）：
  1. `scope-mismatch`：project 库里出现 `scope IN ('profile','shared')` 的节点 → warn（说明写错库了）；
  2. `cross-scope-dupe`：`profile` 与 `shared` 同名 key → warn。
- **测试**：`tests/test_scope.py`（新）——
  - `resolve_scopes`：有 scope.json / 只有 .qmemory / 无 → 三态；
  - 「A 项目会话不命中 B 项目记忆」：两个临时库，断言 recall 结果不含对方 key；
  - 合并排序与权重、预算截断；
  - `default_db_path` 不再把 `~/.qmemory` 当项目域；
  - 兼容：`--scope default` == project。

---

## 11. 迁移与兼容

| 事项 | 处理 |
|---|---|
| 现有 `.qmemory/qMemory.db` | 结构不动（`scope` 列已存在）；`migrate-scope` 把 `scope='default'` → `'project'`，写 `meta.scope_kind='project'` |
| 现有 `--scope` 取值 | 全部保留；`default` → `project` 别名 |
| `QMEMORY_DB` 环境变量 | 继续是最高优先级（显式路径） |
| `sessionEnabled` 的开关 | 仍是 `<!-- qMemory:on -->` 一行，不变 |
| 现 112 个测试 | 走 `--db` 临时库，不受影响；新增测试见 §10 |
| schema_version | 0.3 不需要 bump（不加列）；若要加 `origin` 列再 bump 并写迁移 |

---

## 12. 实施拆分（建议 milestone）

| 步骤 | 内容 | 改动面 | 验收 |
|---|---|---|---|
| S1 | `config.py`：`resolve_scopes(cwd)` / `home_dir()` / 收紧 `default_db_path` 判定 / 读 `scope.json` | ~60 行 | `test_scope.py` 三态 + 不误认 home |
| S2 | `recall(store, q, scope=…)` 与 `Store.node_list(scope=…)` 透传；`gate.turn` 多域合并 + 域标记 + 预算 | ~110 行 | `test_gate.py` 加多域用例 |
| S3 | CLI：`--scope` 全局、`init --domain`、`domains`、`gate --cwd`、`migrate-scope`、`stat --by-scope` | ~120 行 | `test_cli.py` 新用例 |
| S4 | `plugin/lib/index.js`：spawn cwd → session cwd；fail-closed；域缓存；`QEMEMORY_HOME` 透传 | ~30 行 | 手测：两个项目各写一条 → 互不命中 |
| S5 | 审计两规则 + 文档 + README + 版本 0.3.0 | — | `pytest` 全绿 |

**最小可用（只做 G1+G2）**：只改 S4 那 30 行 + S3 的 `--cwd` → 立即得到「按项目单独管理、不同项目不同注入」。
G3（三层域合并）是 S1+S2 的增量。

---

## 13. 需要拍板的开放问题

1. **用户级目录**：`~/.qmemory/` 还是 Windows 的 `%APPDATA%\qMemory\`？建议 `~/.qmemory/`（`QMEMORY_HOME` 可覆盖，跨平台一致）。
2. **项目 ID 自动还是显式**：`scope.json` 手写 `id`，没有就自动（目录名 + git remote 短 hash）？
3. **shared 是否分团队**：`shared` 是否将来拆 `shared:team`？（v0.3 先一个 shared，留 `scope.json` 扩展位）
4. **写入默认**：默认只写 project（建议）；**promote 到 shared 是否需要二次确认**（建议要，一次提示即可）。
5. **`scope='default'` 的历史值**：自动 migrate（建议）还是保留兼容读时归一？

---

## 14. 不选的其它路（记下来，别反复讨论）

- **不装 daemon / 不上服务端**：gate 每轮 spawn 一次 python（8s 超时）已经够快（本地 SQLite 毫秒级）。
- **不在 DSH 侧做权限隔离**：DSH 的 `session/event` 钩子就是全局的，在 qMemory 自己这层用「域 + 路由」解决即可。
- **不用 SQLite ATTACH 跨库 join**：路径/权限各不相同，Python 侧各查一次再合并更可控（每域节点量小）。
- **不为了隔离改 schema**：`scope` 列早就在，缺的只是（a）按项目选库、（b）读时别混。
