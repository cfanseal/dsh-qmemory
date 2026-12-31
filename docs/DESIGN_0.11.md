# qMemory 0.11 · 单机多项目证据星云

| 项 | 值 |
|---|---|
| 状态 | 0.11.1 落地 |
| 方向 | 单机 · DB 唯一真源 · 多项目隔离与显式共享 · 可视化直管 |
| 日期 | 2027-01-01 |

## 1. 方向修正

0.10.x 的主线是「证据层」。0.11 不再投入多机同步，把资源集中到单机体验：

1. 本机多项目：每个项目独立 SQLite，注册表只做索引；
2. 共享显式：`shared` / `profile` 是本机跨项目层，复制而不是移动；
3. 直接看 DB：新的深色星云管理台查看/复核/分享/证据，不再需要打开 Markdown；
4. 公开入口：`QMemory` Python SDK + 本地 HTTP API 共用 core；
5. 迁移 DB-only：bundle JSON + SHA-256；旧 Markdown export/import 仅为兼容视图。

## 2. 本机多项目

- `~/.qmemory/projects.db`：项目索引（path / domain_id / title / last_opened_at）。
- 每个项目仍只有 `<repo>/.qmemory/qMemory.db`，物理隔离不共享。
- `qmemory init` 注册当前项目；`qmemory projects list/add` 管理索引。
- 管理台的空间切换只允许打开注册表中的项目；不接受任意路径。
- `qmemory promote` / SDK `promote`：项目 → shared/profile，保留原项目记录。
- 共享时带 sources/evidence；自然键幂等，证据也进入目标库。
- 默认检索只看当前库；跨域必须显式 `scopes` 或手选空间。

## 3. 管理台

`qmemory serve` 的 `/` 改为单页深色星云主题：

![qMemory 0.11 管理台总览](screenshots/console-dashboard-0.11.png)

- 空间切换：当前项目 / 已注册项目 / shared / profile / harness；
- 总览：节点/边/来源/证据/复核/到期指标、健康环、最亮记忆；
- 星图：Canvas 力导向、发光节点、关系边、缩放/拖拽、筛选；
- 记忆库：过滤 + 点击打开全貌抽屉；
- 复核：open impacts / 到期断言 / stale / 孤儿断言；
- 来源证据：来源卡片、证据表、添加来源/绑定证据；
- 项目与共享：空间卡片、注册项目、显式共享；
- 系统 / API：SDK 片段与本地 HTTP 路由。

写操作全部经 core：review / revise / archive / restore / delete / promote /
source_add / evidence_add；Web 层不放业务规则。

## 4. 公开 SDK

`from qmemory import QMemory`。核心语义：

```python
with QMemory() as mem:
    mem.add(...)
    mem.search("...", scopes=("project", "shared"))
    mem.source_add(...)
    mem.evidence_add(...)
    mem.promote("key", to="shared")
    mem.export_bundle("qmemory.bundle.json")
```

完整接口见 [`API.md`](API.md)。SDK 是 core 的薄门面，CLI / HTTP / SDK 不复制业务逻辑。

## 5. 非目标

- 不做 CRDT / 多机自动合并（保留历史 sync 命令兼容，不作为 0.11 主线）；
- 不引入前端构建链、CDN、第三方运行时；
- 不把 Markdown 作为主管理界面；`memory/` 只是可重建的兼容视图；
- 不做云端账号体系、自动交易、自动改 verdict。

## 6. 验收

- 项目 A 默认检索不到项目 B 和 shared；显式 `scopes` 才读到 shared；
- `promote` 后 shared 有节点 + 来源 + 证据，项目库原记录保留；
- `qmemory projects` 可列/注册项目，注册表是 SQLite；
- 管理台在真实浏览器可切空间、开节点抽屉、跑星图，控制台无错误；
- SDK 覆盖 add/search/get/review/source/evidence/promote/bundle；
- `bundle export/import` 可迁移，旧 Markdown 导出可兼容；
- ruff / mypy / wheel / pytest / JS / bench 不退化。
