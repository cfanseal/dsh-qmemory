# tests/ · 单元测试

- 标准库 `unittest` 编写（**0 第三方依赖**），`pytest` 亦可直接跑
- 全部用 `:memory:` SQLite 或 `tempfile`：**不写项目数据、不联网**
- 一个被测模块一个 `test_*.py`；`_base.py` 提供内存库基类 `StoreCase`

```bash
python -m unittest discover -s tests      # 标准库跑法
python -m pytest -q                       # 等价（更紧凑的输出）
```

## 测试矩阵

| 文件 | 被测模块 | 条数 | 覆盖点 |
|---|---|---:|---|
| `test_store.py` | `store.py` | 16 | nodes 增改/校验、edges upsert 与权重/direction、uses、asserts、candidates 幂等、findings、持久化、schema v6 |
| `test_graph.py` | `graph.py` | 13 | 公式（亮度/边权/星等）、衰减、stage 因子、refresh、星座、star_map、大图节点上限 |
| `test_recall.py` | `recall.py` | 9 | top-1 命中、trigger>title>claim>body、shown≠hits、边扩展、inactive 过滤、k 截断、可选 embedding |
| `test_feedback.py` | `feedback.py` | 5 | mark_shown、accepted/rejected、adoption 统计、judge、空库 None |
| `test_revise.py` | `revise.py` | 8 | 必填 as_of+falsified_by、逃生阀留痕、冲突提醒、note 修订、新版本 supersedes、二次修订 |
| `test_verify.py` | `verify.py` | 7 | 到期断言、判 false→falsified、判 true→supported（兼容转 review）、void、stale 与 TTL、report |
| `test_emerge.py` | `emerge.py` | 5 | tension/question/isolated 候选、幂等、accept/dismiss、转化率 |
| `test_score.py` | `score.py` | 5 | 空库 None（不是 0）、16 指标数值、健康度、每指标带公式 |
| `test_audit.py` | `audit.py` | 10 | strength 常量、孤儿边、缺 falsified_by、逃生阀豁免、stale、never-used、幂等、修复后 fixed、legacy-edge-direction |
| `test_export_ui.py` | `export.py` / `ui.py` | 7 | 导出 md+INDEX+star_map、parse/import 往返（含 confidence）、不回灌 hits、sources/evidence sidecar 往返、旧导出无 sidecar 兼容、静态星图内嵌数据 |
| `test_bench.py` | `bench.py` | 5 | 读 JSONL、36 题 recall 阈值、hard 集阈值、表格、写 markdown |
| `test_gate.py` | `gate.py` / `views.py` | 7 | turn 回想+规则、无命中、空 query、规则确定性、brief ≤500 字、source metadata、token 预算 |
| `test_cli.py` | `cli.py` + `config.py` | 11 | 必填报错、逃生阀、全链路（add→search→link→use→stat→assert→verify→revise→audit→emerge→export→ui→gate→brief）、`--db` 前后置、错误码、旧库名迁移、无项目库 brief 不建库 |
| `test_structure.py` | 包布局 / 本目录约定 | 11 | 顶层目录、包顶只有入口文件、`core/` 34 模块、`plugin/` 在包内、pyproject entry point、文档齐全、`.gitignore` 覆盖运行期目录、benchmark 在位、插件展示元数据齐全 |
| `test_scope.py` | `scopes.py` | 21 | 四层域解析、harness 白名单、加权 RRF、scope 过滤、CLI `gate --cwd`、`promote`、scope-mismatch 审计 |
| `test_jobs.py` | `jobs.py` | 6 | `--when` 解析、白名单、tick 幂等、pause/lock、job-orphan 审计、成功率与 fanout |
| `test_admin.py` | `admin.py` | 16 | 总览/检索/节点全貌 API、POST token、Host 校验、只读模式、多域与未知域 404、旧 schema 409 提示、复核/归档/共享/结果写入、项目切换隔离、QMemoryClient、/ledger |
| `test_plugin_install.py` | `install.py` | 2 | 卸载时保留 profile 里别人的 cordis 条目；DSH_HOME 新目录/旧目录回退 |
| `test_js_plugin.py` | `lib/index.js` | 1 | 跑 `tests/js/plugin.test.mjs`（无独立 node 时可用 DSH 自带 Node） |
| `test_ledger.py` | `review.py` / `impact.py` / `revise.py` / `score.py` | 28 | schema v3/v4 迁移与只读、review 状态机/事务/幂等/reopen、无 assert 的 reopen 重置 false 断言、impact 方向与去重、排期两层、revise 迁移、A1–A6/A13–A25 |
| `test_report_ledger.py` | `report.py` | 5 | scope/key 不泄露、reviews/impacts 全正文、redact、since/until 活动流、as_of、confidence |
| `test_cli_ledger.py` | `cli.py` | 10 | add --confidence、review/review-queue/impact/report JSON、revise 新选项、link 方向确认、legacy audit、旧 assert judge 兼容、archive/restore/delete、trail verify/篡改 |
| `test_archive_calibration.py` | `calibration.py` / `archive.py` | 8 | Brier/ECE 复算、无样本 None、校准 latest review、归档/恢复/软删除、delete 的 `deleted:` 标记、导出往返 |
| `test_ledger_ui.py` | `ledger_ui.py` | 2 | 离线台账页内容、CLI 生成 |
| `test_mcp.py` | `mcp.py` | 5 | JSON-RPC initialize/ping、只读 tools/list、tools/call、只读 audit 不写 findings、stdio 循环 |
| `test_bundle.py` | `bundle.py` | 2 | 导出/导入往返、SHA-256 篡改检测、非空拒绝/merge |
| `test_sync.py` | `sync.py` | 5 | push/pull/status、token 鉴权、非空 pull 必须 merge、name 校验、TLS cert/CA、push 冲突需 force |
| `test_embeddings.py` | `embeddings.py` | 5 | 命令 stdin/stdout JSON、缓存、错误输入、recall cosine、gate 失败回退、CLI search 接入 |
| `test_evidence.py` | `store.py` / `ingest.py` / `report.py` | 9 | schema v6 sources/evidence、自然键与部分 upsert、幂等与校验、JSONL 批量摄取、report redact、bundle、CLI |
| `test_outcomes.py` | `store.py` / `score.py` / `report.py` | 4 | outcomes 幂等/alpha、覆盖率/命中率指标、报告/redact、bundle、CLI |
| `test_demo.py` | `qmemory/demo/` / `cli.py` | 4 | 包内脱敏 SQL 可加载（89 节点/386 边）、正文与隐私扫描、独立用户级库且不注册项目、复用/`--reset`、wheel package-data |
| `test_sdk.py` | `sdk.py` / `scopes.py` | 4 | `QMemory` 默认项目隔离、跨域显式 scopes、add/get/review/证据/promote/bundle、项目注册表、CLI projects |
| `_base.py` | — | — | `StoreCase`：内存库 + `add()` 默认 `as_of`/`falsified_by`；把项目根加入 `sys.path` |

**合计：256 条**（`python -m pytest -q` 实测；含 JS 侧 `tests/js/plugin.test.mjs` 17 条 `node --test`）。

> 测试的 import 路径：`from qmemory.core import recall`、`from qmemory.core.store import Store`
> （`qmemory` 包顶只 re-export，实现在 `qmemory/core/`；插件在 `qmemory/plugin/`）。

## 写新测试的规矩

1. 文件名 `test_<模块>.py`，继承 `_base.StoreCase`（自动有 `self.store` 与 `self.add(...)`）
2. 任何对「今天」敏感的断言，**显式传 `today="2026-12-30"`**（`_base.TODAY`），不依赖系统时钟
3. 断言数值时用 `assertAlmostEqual`，不要打印浮点全串
4. 改到公式（亮度 / 边权 / 指标）时，同时改 `docs/METRICS.md` 并在这里说明
5. 改了目录布局 → 同步 `docs/STRUCTURE.md` 与 `test_structure.py`
