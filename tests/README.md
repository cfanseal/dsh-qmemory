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
| `test_store.py` | `store.py` | 16 | nodes 增改/校验、edges upsert 与权重、uses、asserts、candidates 幂等、findings、持久化 |
| `test_graph.py` | `graph.py` | 12 | 公式（亮度/边权/星等）、衰减、stage 因子、refresh、星座、star_map |
| `test_recall.py` | `recall.py` | 9 | top-1 命中、trigger>title>claim>body、shown≠hits、边扩展、inactive 过滤、k 截断、可选 embedding |
| `test_feedback.py` | `feedback.py` | 5 | mark_shown、accepted/rejected、adoption 统计、judge、空库 None |
| `test_revise.py` | `revise.py` | 8 | 必填 as_of+falsified_by、逃生阀留痕、冲突提醒、note 修订、新版本 supersedes、二次修订 |
| `test_verify.py` | `verify.py` | 7 | 到期断言、判 false→falsified、判 true→supported、void、stale 与 TTL、report |
| `test_emerge.py` | `emerge.py` | 5 | tension/question/isolated 候选、幂等、accept/dismiss、转化率 |
| `test_score.py` | `score.py` | 5 | 空库 None（不是 0）、6 指标数值、健康度、每指标带公式 |
| `test_audit.py` | `audit.py` | 10 | strength 常量、孤儿边、缺 falsified_by、逃生阀豁免、stale、never-used、幂等、修复后 fixed |
| `test_export_ui.py` | `export.py` / `ui.py` | 5 | 导出 md+INDEX+star_map、parse 往返、import 回灌（不回灌 hits）、静态星图内嵌数据 |
| `test_bench.py` | `bench.py` | 5 | 读 JSONL、36 题 recall 阈值、hard 集阈值、表格、写 markdown |
| `test_gate.py` | `gate.py` | 5 | turn 回想+规则、无命中、空 query、规则确定性、brief ≤500 字 |
| `test_cli.py` | `cli.py` + `config.py` | 10 | 必填报错、逃生阀、全链路（add→search→link→use→stat→assert→verify→revise→audit→emerge→export→ui→gate→brief）、`--db` 前后置、错误码、旧库名迁移 |
| `test_structure.py` | 包布局 / 本目录约定 | 11 | 顶层目录、包顶只有入口文件、`core/` 16 模块、`plugin/` 在包内、pyproject entry point、文档齐全、`.gitignore` 覆盖运行期目录、benchmark 在位、插件展示元数据齐全 |
| `test_scope.py` | `scopes.py` | 21 | 四层域解析、harness 白名单、加权 RRF、scope 过滤、CLI `gate --cwd`、`promote`、scope-mismatch 审计 |
| `test_jobs.py` | `jobs.py` | 6 | `--when` 解析、白名单、tick 幂等、pause/lock、job-orphan 审计、成功率与 fanout |
| `test_admin.py` | `admin.py` | 9 | 总览/检索/节点 API、POST token、Host 校验、只读模式、多域与未知域 404 |
| `test_plugin_install.py` | `install.py` | 1 | 卸载时保留 profile 里别人的 cordis 条目 |
| `test_js_plugin.py` | `lib/index.js` | 1 | 跑 `tests/js/plugin.test.mjs`（无独立 node 时可用 DSH 自带 Node） |
| `_base.py` | — | — | `StoreCase`：内存库 + `add()` 默认 `as_of`/`falsified_by`；把项目根加入 `sys.path` |

**合计：151 条**（`python -m pytest -q` 实测；含 JS 侧 `tests/js/plugin.test.mjs` 12 条 `node --test`）。

> 测试的 import 路径：`from qmemory.core import recall`、`from qmemory.core.store import Store`
> （`qmemory` 包顶只 re-export，实现在 `qmemory/core/`；插件在 `qmemory/plugin/`）。

## 写新测试的规矩

1. 文件名 `test_<模块>.py`，继承 `_base.StoreCase`（自动有 `self.store` 与 `self.add(...)`）
2. 任何对「今天」敏感的断言，**显式传 `today="2026-12-30"`**（`_base.TODAY`），不依赖系统时钟
3. 断言数值时用 `assertAlmostEqual`，不要打印浮点全串
4. 改到公式（亮度 / 边权 / 指标）时，同时改 `docs/METRICS.md` 并在这里说明
5. 改了目录布局 → 同步 `docs/STRUCTURE.md` 与 `test_structure.py`
