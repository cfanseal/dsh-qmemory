# 0.5.0 落地清单（照 R03 的 52 条）· 2026-12-31

> 本轮把 **R01/R02/R03 的 52 条（QM-01~52）** 里能落地的都改了，并实现了 0.3 多域 · 0.4 harness/jobs · 0.5 管理台。
> 状态：**138 passed**（含 JS node --test 4 条）· bench 36 题 100% / hard 90% 不掉。
> 版本号：`0.5.0`（pyproject / `qmemory/core/__init__.py` / plugin package.json / index.js / `--version` 一致）。

---

## 1. 52 条 → 状态

| 编号 | 状态 | 改在哪 / 怎么验 |
|---|---|---|
| QM-01 | ✅ | `plugin/install.py` uninstall 先读后写；`tests/test_plugin_install.py`（`- id: other` 卸载后还在） |
| QM-02 | ✅ | `recall.recall` 相关度下限：`t<=0 and e<=0 and c<=0` → 不要（纯亮度填充没了）；`tests/test_scope.py::test_no_brightness_fill` |
| QM-03 | ✅ | `recall.expand` 不再返回种子（`parts.edge` 无边=0）；`test_no_seed_in_edge_part` |
| QM-04 | ✅ | `graph.rel_weight` 未知 rel → **0.7**（`UNKNOWN_REL_WEIGHT`） |
| QM-05 | ✅ | 导出文件名 `safe_filename(key)-sha1_short(key,6).md`（单射，不再撞车） |
| QM-06 | ✅ | `store.node_put` 更新分支 `escape_flag=MAX(escape_flag, ?)`（只增不减） |
| QM-07 | ✅ | `revise.remember` 遇 `superseded` 节点 → `ValueError`（不能复活） |
| QM-08 | ✅ | `qmemory bench` 写 `meta.recall_at_k`；`score.metrics` 读它，`stat` 不再恒为 `—` |
| QM-09 | ✅ | `score.star_health`：`stale_rate is None` → 该项按 0 计（不再白得 0.3） |
| QM-10 | ✅ | `emerge.accept` 有动作：tension→pending 边、question→补节点、isolated→cooccur 边 |
| QM-11 | ✅ | `recall` 的 `via` 第三档改 `brightness`；embedding 命中才标 `embedding` |
| QM-12 | ✅ | `index.js sessionEnabled` 无 cwd / 异常 → `false`（fail-closed） |
| QM-13 | ✅ | `store.edge_add` 校验端点存在（CLI 侧本来有） |
| QM-14 | ✅ | `store.node_put` 校验 `kind in KINDS`（不再是死常量） |
| QM-15 | ✅ | `recall._cosine` 维度不一致 → `ValueError` |
| QM-16 | ✅ | `bench.build_corpus_store` 基准日由语料最大 `as_of` 推导（不再写死） |
| QM-17 | ✅（部分） | BENCHMARK_hard 复跑命令改为 `golden_hard.jsonl`；112→138 已同步 |
| QM-18 | ✅ | `store.finding_upsert(..., subject=)` 稳定主体键；`audit._rules_with_subject` |
| QM-19 | ✅ | 插件 spawn cwd = `session.header.cwd`；`gate --cwd`；`routeOf` 导出 |
| QM-20 | ✅ | 读取侧参数叫 **`--scopes`**（`search --scopes` / `gate --scopes`），`add --scope` 仍是写入域 |
| QM-21 | ✅ | 跨域合并用**加权 RRF**：`Σ w/(60+rank)`（w: 1.0/0.9/0.6/0.4）；`gate.turn_scoped` |
| QM-22 | ✅ | `scopes.resolve` 只认「有 qMemory.db 或 (scope.json 且有库)」；`Store(readonly=True)` 走 `mode=ro` |
| QM-23 | ✅ | `config._is_project_dir` 收紧：没有 scope.json / qMemory.db 的 `.qmemory` 不算项目域（`~/.qmemory` 不再被误判） |
| QM-24 | ⏳（promote 暂未做） | 「promote → 用户级域 + origin」**没做**（0.4/0.5 未含）；留 0.6 |
| QM-25 | ✅ | `qmemory migrate-scope [--move]`：`default→project`，可选把 shared/profile 行搬去用户级库 |
| QM-26 | ✅ | 优先级 `--db > --cwd（项目路由） > QMEMORY_DB > 向上找`（`config.resolve_db`） |
| QM-27 | ✅ | `audit.run(..., extra_stores=)` + `qmemory audit --all-scopes`（cross-scope-dupe） |
| QM-28 | ✅ | `tests/js/plugin.test.mjs`（node --test 4 条）+ `tests/test_js_plugin.py`（无 node 自动 skip） |
| QM-29 | ✅ | 插件缓存 60s → **5s**（`EN_CACHE_MS`） |
| QM-30 | ⏳（部分） | 新文档已进 README 目录树；STRUCTURE/DESIGN 未逐条同步 |
| QM-31 | ⚠ 取舍 | fail-closed 把「没 cwd 的会话」关掉（没写 AGENTS.md 降级）；按 QM-12 优先 |
| QM-32 | ✅ | jobs 设计改成 **session/event 触发**（`qmemory job tick`），无 tick/daemon（设计已改；插件**尚未**每轮调 tick） |
| QM-33 | ✅ | `gate` 逐行累加装预算（放不下 break，不再 `[:900]` 硬切）；claim 截 56；`test_merged_rrf_and_budget` ≤900 |
| QM-34 | ✅ | harness id `^[a-z0-9._-]{1,32}$` + `harness_db` 断言在 `home/harness/` 内；**没给 `QMEMORY_HARNESS` 就不读 harness 域** |
| QM-35 | ✅（文档） | 0.3.0 验收 = 6.9（`DESIGN_SCOPES_PLUS` 已改） |
| QM-36 | ✅（文档） | 12 生态 +1.0 打折成 +0.5；基线 7.47→7.59（`SCORE_MAX_PLAN` 未动） |
| QM-37 | ✅ | 白名单 = `verify/refresh/bench/export/gate`（无 report）；锁「拿到就跑、跑完释放」 |
| QM-38 | ✅ | tick 按 `(job, date)` 去重（`runs.jsonl`）；错过可补跑；`test_tick_idempotent_per_day` |
| QM-39 | ✅ | `nodes.scope` 扩 `harness:<id>`；`scope.json` 把 `harness` 写入默认层列表；audit scope-mismatch |
| QM-40 | ✅ | `score.METRICS["jobs_success_rate"]` + formula + `jobs.success_rate` |
| QM-41 | ✅ | `fanout` 只落盘 `.qmemory/jobs/fanout/<id>.json`；不调用 `ctx.agents.create` |
| QM-42 | ✅ | 写死一版：`score = Σ w_scope/(60+rank_i)`（gate.py 注释） |
| QM-43 | ✅ | `Store(path, readonly=True)`：`file:...?mode=ro` + 跳过 `_init_schema`；`test_readonly_store` |
| QM-44 | ✅ | `admin`：每请求一条短连接 + 写路径 `_LOCK`（不共享 Store） |
| QM-45 | ✅ | 所有写只走 `do_POST`（没有 PUT 路由）；非 GET/HEAD 必带 token |
| QM-46 | ✅ | `/api/search` 改 GET + `record_shown=False`（只读不写库） |
| QM-47 | ✅ | `/api/node?key=<urlencoded>`（不再 `/api/node/<key>`） |
| QM-48 | ✅ | admin 每个写 handler 后 `graph.refresh(st)` |
| QM-49 | ✅ | `admin._Server.allow_reuse_address = (os.name != "nt")`；端口 `_pick_port` |
| QM-50 | ✅ | token 来源 `QMEMORY_ADMIN_TOKEN` > `.qmemory/admin_token`（`--token` 仍在，文档标注不推荐） |
| QM-51 | ✅ | `core/trail.py`：`.qmemory/audit.log` JSONL + prev/sha 链 + `verify_chain`；CLI 写在 add/use/revise/assert judge + admin |
| QM-52 | ✅ | Host 白名单；非 loopback 绑定时把绑定地址也加白名单 |

---

## 2. 0.3 / 0.4 / 0.5 新功能（本轮落地）

- **0.3 多域**：`core/scopes.py`（resolve/open/init）；`config.home_dir / harness_id / harness_db / find_project_root`；
  `gate.turn_scoped`（4 层、加权 RRF、逐行 900 字）；`qmemory domains / init --domain / migrate-scope / gate --cwd / search --scopes`。
- **0.4**：harness 域（`QMEMORY_HARNESS`）；`core/jobs.py` + `qmemory job add/list/tick/log/pause/resume/fanout`；
  `score.METRICS["jobs_success_rate"]`。
- **0.5**：`core/admin.py` + `qmemory serve`（总览 / 星图 / 检索 / 系统 4 个页签 + `/api/*`；
  token + Host 校验 + `--read-only` + 只读连接）；`qmemory last`（回合记忆栏，读 `gate_last.json`）。
- **其它**：`qmemory gate` 写 `.qmemory/gate_last.json`（含 sha）；`trail.py` 审计台账；`qmemory ui` 静态星图保留。
- **测试**：新增 `test_scope.py` / `test_jobs.py` / `test_admin.py` / `test_js_plugin.py` / `test_plugin_install.py`
  + `tests/js/plugin.test.mjs` → 总数 **112 → 138**；bench 36 题 / hard 10 题数字不变。

## 3. 仍然没做的（别在 R04 里当已修）

1. **QM-24 promote / origin**：`qmemory promote <key> --to shared|profile` 没实现（源域 → 用户级域 + 来源记录）。
2. **QM-30 文档同步**：`docs/STRUCTURE.md`、`docs/DESIGN.md` 的模块清单/规则数（16→20、9→12 条规则）还没逐条改。
3. **插件还没自动调 `job tick`**：当前 `job tick` 要手动 / 宿主调（设计上挂 `session/event`，代码没接上）。
4. **`timeline replay` / `qmemory diff` / embedding provider**（原 0.6 计划）未做。
5. 版本号 0.5.0 但 **0.3 提案里 `promote` 的 §8** 尚未实现。
