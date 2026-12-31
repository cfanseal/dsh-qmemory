# qMemory 0.11 · 公开 API / SDK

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
| `metrics(today=None)` | 12 指标 + 健康度 |
| `source_add(title=..., kind=..., ...)` | 写来源（自然键幂等/部分 upsert） |
| `evidence_add(node_key, source_id, ...)` | 绑定原文证据 |
| `sources(kind=None, grade=None, limit=500)` | 来源列表 |
| `evidence(node_key=None, source_id=None, stance=None, limit=500)` | 证据列表 |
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

## 5. 迁移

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
（Markdown sidecar）仍在，但定位为兼容视图；0.11 的单机管理不需要它。

## 6. 本地 HTTP API

`qmemory serve` 暴露同一套本机只读/写入面，默认只绑 `127.0.0.1`，写请求要
`X-QMemory-Token`。

```text
GET  /api/overview          GET /api/graph      GET /api/nodes
GET  /api/node?key=...      GET /api/spaces     GET /api/projects
GET  /api/review-queue      GET /api/sources    GET /api/evidence
GET  /api/metrics           GET /api/system

POST /api/add               POST /api/review     POST /api/revise
POST /api/archive           POST /api/restore    POST /api/delete
POST /api/promote           POST /api/source/add POST /api/evidence/add
POST /api/projects/add      POST /api/use        POST /api/audit/run
```

- 已注册项目用 `project=<pid>`；当前项目可省略；共享层用 `domain=shared|profile|harness:<id>`。
- `GET` 只读；`/api/search` 不记 `shown`。
- 管理台 `/` 就是这套 API 的可视化客户端，所有写操作都走 core，不另造业务逻辑。

## 7. 边界

- **单机**：0.11 不新增多机同步；现有 sync 命令保留为历史/实验能力，不是主线。
- **DB only**：管理台、SDK、迁移、证据层都直接读写 SQLite；不要求先生成 Markdown。
- **隔离优先**：默认项目库；共享必须显式 `scopes` / 切换空间 / `promote`。
