# qMemory 1.0 · 公开 API / SDK

> 单机、DB 唯一真源、默认项目隔离；跨项目只通过显式 `scopes` 或 `promote` 共享。
> Markdown 导出/导入是兼容视图，不是管理或迁移主路径。

## 1. 快速开始

```python
from qmemory import QMemory

with QMemory() as mem:                  # 当前项目（cwd 路由）
    mem.add("毛利率将回升", key="thesis.gm", as_of="2026-12-20",
            falsified_by="连续两季毛利率下滑", tags="投研,估值")
    print(mem.search("毛利率", k=5))
    print(mem.get("thesis.gm"))
```

`QMemory` 以当前项目库为默认边界。它不会因为 `shared.db` / `profile.db` 存在而
自动把别的项目或跨项目记忆混进结果；跨域检索必须明确传 `scopes`。

```python
with QMemory() as mem:
    # 只读当前项目
    mem.search("估值")

    # 显式读取本机共享层
    mem.search("估值", scopes=("project", "shared", "profile"))
```

## 2. 构造与项目

```python
QMemory(path=None, cwd=None, readonly=False)
```

- `path`：显式数据库路径；省略时按 `cwd` 找项目根，再落到 `.qmemory/qMemory.db`。
- `cwd`：项目路由目录。
- `readonly`：只读连接；检索默认 `record_shown=False`。

```python
QMemory.projects()                         # 本机注册项目
QMemory.register_project("/path/to/proj")  # 只登记路径，不复制记忆
```

每个项目仍是独立 SQLite。`~/.qmemory/projects.db` 只是项目索引；知识不写进索引。
`~/.qmemory/shared.db` / `profile.db` 是本机显式的跨项目层。

## 3. 方法

| 方法 | 作用 |
|---|---|
| `search(query, k=6, scopes=None, include_inactive=False, record_shown=False)` | 默认只查当前库；传 `scopes` 才跨域 |
| `get(key)` | 返回 `node / edges / asserts / reviews / impacts / evidence / sources` |
| `add(claim, key=..., as_of=..., falsified_by=..., ...)` | 写节点（判断/事实/实体/观点/问题） |
| `revise(key, note=..., new_claim=..., ...)` | 修订/出新版本 |
| `review(key, decision, evidence=..., assert_id=..., ...)` | 唯一 verdict 复核入口 |
| `use(key, outcome="accepted", right=..., purpose=...)` | 记采用 |
| `assert_add(text, due, key=..., group="default")` | 挂到期断言 |
| `asserts(key=None, status=None)` | 列出断言 |
| `review_queue(today=None, ttl_days=90)` | 统一复核队列 |
| `metrics(today=None)` | 16 指标 + 健康度 |
| `source_add(title=..., kind=..., ...)` | 写来源（自然键幂等/部分 upsert） |
| `evidence_add(node_key, source_id, ...)` | 绑定原文证据 |
| `sources(kind=None, grade=None, limit=500)` | 来源列表 |
| `evidence(node_key=None, source_id=None, stance=None, limit=500)` | 证据列表 |
| `outcome_add(node_key, outcome=..., horizon=..., return_pct=..., benchmark_return_pct=..., alpha_pct=..., ...)` | 写结果/复盘（同 node/horizon/evaluated_at 幂等） |
| `outcomes(node_key=None, horizon=None, limit=500)` | 结果列表 |
| `promote(key, to="shared")` | 复制节点 + 来源/证据到 shared/profile |
| `archive(key, reason="")` / `restore(key)` / `delete(key, reason="")` | 归档/恢复/软删除 |
| `export_bundle(path)` / `import_bundle(path, merge=False)` | DB-only 迁移/备份 |
| `counts()` / `raw()` | 表计数 / 底层信息 |

错误沿用 core 的异常语义：`ValueError`（输入/状态）、`KeyError`（不存在）、
`review.ReviewError`（带稳定 code 的复核错误）。

## 4. 本机共享

```python
with QMemory() as mem:
    mem.add("毛利率将回升", key="thesis.gm", as_of="2026-12-20",
            falsified_by="连续两季下滑")
    sid, _ = mem.source_add(title="2025 年报", kind="filing", grade="A",
                            url="https://example.com/ar2025")
    mem.evidence_add("thesis.gm", sid, quote="毛利率 42%", locator="p.12")
    r = mem.promote("thesis.gm", to="shared")
    print(r["origin"], r["sources"], r["evidence"])
```

`promote` 是显式复制：节点保留项目库原记录，同时把来源和证据带到用户级库。
它不是隐式全局记忆；项目 A 的普通检索仍然不会读共享库，除非显式传 `scopes`
或直接从管理台切换到 shared/profile。

## 5. 结果 / 复盘

```python
with QMemory() as mem:
    mem.outcome_add("thesis.gm", outcome="hit", horizon="1Y",
                    evaluated_at="2027-01-31", return_pct=12.5,
                    benchmark_return_pct=5.0, max_drawdown_pct=-8,
                    catalyst_hit=True, note="毛利率逻辑兑现")
    rows = mem.outcomes(node_key="thesis.gm")
```

- `outcome ∈ {hit, miss, partial, neutral}`
- `alpha_pct` 缺省且 return/benchmark 都有值时自动计算 `return - benchmark`
- 可带 `source_id` 关联来源；同一 `node_key + horizon + evaluated_at` 会更新而不是新增
- 结果进入 `score` 的 `outcome_coverage` / `outcome_hit_rate` / `outcome_avg_alpha`

## 6. 迁移

```python
with QMemory("new/.qmemory/qMemory.db") as dst:
    dst.import_bundle("qmemory.bundle.json")
```

CLI 等价：

```bash
qmemory bundle export --out qmemory.bundle.json
qmemory bundle import --in qmemory.bundle.json
```

`bundle` 带全部表与 SHA-256。旧的 `export --dir memory` / `import --dir memory`
（Markdown sidecar）仍在，但定位为兼容视图；1.0 的单机管理不需要它。

## 7. 本地 HTTP API

`qmemory serve` 暴露同一套本机只读/写入面，默认只绑 `127.0.0.1`，写请求要
`X-QMemory-Token`。

```text
GET  /api/overview          GET /api/graph      GET /api/nodes
GET  /api/node?key=...      GET /api/spaces     GET /api/projects
GET  /api/review-queue      GET /api/sources    GET /api/evidence
GET  /api/outcomes          GET /api/metrics    GET /api/system

POST /api/add               POST /api/review     POST /api/revise
POST /api/archive           POST /api/restore    POST /api/delete
POST /api/promote           POST /api/source/add POST /api/evidence/add
POST /api/outcome/add       POST /api/projects/add POST /api/use
POST /api/audit/run
```

- 已注册项目用 `project=<pid>`；当前项目可省略；共享层用 `domain=shared|profile|harness:<id>`。
- `GET` 只读；`/api/search` 不记 `shown`。
- 管理台 `/` 就是这套 API 的可视化客户端，所有写操作都走 core，不另造业务逻辑。

## 8. 本地 HTTP 客户端

```python
from qmemory import QMemoryClient

client = QMemoryClient("http://127.0.0.1:8765")  # token 从 env 或 ~/.qmemory/admin_token 读取
client.search("估值", k=5)
client.get("thesis.gm")
client.outcome_add("thesis.gm", outcome="hit", return_pct=12.5,
                   benchmark_return_pct=5.0)
```

`QMemoryClient` 只连本地 `qmemory serve`；写请求自动带 `X-QMemory-Token`，
支持 `project=` / `domain=` 显式指向注册项目或 shared/profile。

## 9. 公开 Demo 数据

`qmemory demo` 加载包内 [`qmemory/demo/qmemory-demo.sql`](../qmemory/demo/qmemory-demo.sql)
到独立的用户级库（默认 `~/.qmemory/demo/demo.db`），不会注册或修改当前项目库。
这是 CLI/管理台入口，不新增 HTTP API：

```bash
qmemory demo
qmemory demo --prepare-only
qmemory demo --reset
qmemory demo --stop
```

Demo 只带 89 个节点、386 条边、3 次采用、1 条待复核断言；`sources` / `evidence` /
`outcomes` 为空。要测试这些 API，请在 demo 副本上自己写入，或使用项目库。
说明见 [`DEMO.md`](DEMO.md)。

同一套数据还有一个无需后端的单文件静态版：[`docs/demo/index.html`](demo/index.html)，
GitHub Pages 地址为 <https://cfanseal.github.io/dsh-qmemory/demo/>；静态页只读，
用内嵌 API 响应替代本地服务。

## 10. 边界

- **单机**：1.0 不新增多机同步；现有 sync 命令保留为历史/实验能力，不是主线。
- **DB only**：管理台、SDK、迁移、证据层都直接读写 SQLite；不要求先生成 Markdown。
- **隔离优先**：默认项目库；共享必须显式 `scopes` / 切换空间 / `promote`。
