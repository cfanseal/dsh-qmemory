# 目录规划（STRUCTURE）

> 本文件是「东西该放哪」的规则书；`tests/test_structure.py` 会在单测里守这些约定。
> 原则：**默认运行时代码全在包 `qmemory/` 里**（`core/` 放实现、`plugin/` 放 DSH 插件、`demo/` 放公开 Demo）+ 五个支撑目录 + 可选 `rust/` 扩展 + 三个运行期目录（不入库）。

## 1. 顶层布局

```
qMemory/
├── qmemory/              # ① 唯一的 Python 包（0 第三方依赖）
│   ├── __init__.py       #   版本 + 公开 API re-export（from qmemory.core import ...）
│   ├── __main__.py       #   python -m qmemory
│   ├── core/             #   ② 核心实现（34 个模块，按六层分区）
│   ├── plugin/           #   ③ DSH 薄壳插件（不单独放顶层）
│   │   ├── cordis.patch.yml
│   │   ├── package.json
│   │   ├── lib/index.js / runner.js / tools.js
│   │   ├── client.js
│   │   ├── install.py
│   │   ├── locale/en.json · locale/zh.json
│   │   ├── icon.svg
│   │   ├── docs/DETAIL.md · docs/DETAIL.zh.md · docs/preview.svg
│   │   └── README.md
│   └── demo/             #   ④ 公开 Demo 数据（包内 SQL；qmemory demo）
│       ├── __init__.py
│       ├── qmemory-demo.sql
│       └── README.md
├── tests/                # ⑤ 单元测试（标准库 unittest；pytest 亦可）→ tests/README.md
├── bench/                # ⑥ benchmark 数据：corpus / golden / golden_hard（+ README）
├── docs/                 # ⑦ 设计与口径：DESIGN / METRICS / COMPARISON / STRUCTURE / BENCHMARK / DEMO
│                         #    · DESIGN_SCOPES / DESIGN_SCOPES_PLUS / DESIGN_ADMIN_UI 提案 · 推广页 index.html
│                         #    · 静态 Demo demo/index.html（单文件，无后端）
├── examples/             # ⑧ 可运行例子：quickstart.py / load_seed.py
├── templates/            # ⑨ 领域模板：investing/seed.jsonl
├── rust/qmemory_fast/    # 可选 Rust PyO3 热路径（默认不装；不进主 wheel）
├── .github/workflows/    # CI：unittest + bench（Python 3.11 / 3.12）
├── README.md             # 入口文档（安装 / 用法 / benchmark / 对照）
├── AGENTS.md             # 给 agent 的一页：一行开关 + 四条纪律 + 命令表
├── LICENSE               # MIT（quickstudy / Thomas Yang）
├── pyproject.toml        # 打包：packages = qmemory, qmemory.core, qmemory.demo（含 plugin/demo 数据）；entry point = qmemory.core.cli:main
├── .gitignore            # 运行期数据（.qmemory/ · memory/ · *.db）不入库
└── .gitattributes        # 行尾统一 LF
```

**为什么这样切**

- **包顶只有两个入口文件**（`__init__.py` / `__main__.py`）：`qmemory` 是个薄壳包，看到就知道从哪进。
- **`core/`**：所有实现（34 个模块）。不再散在包根，避免「包根一半是代码一半是包」。
- **`plugin/` 在包内**：DSH 插件（cordis 配置 + JS 薄壳 + 安装器）随 `qmemory` 包一起分发，
  不再单独占顶层目录；`plugin/install.py` 的项目根 = `dirname(dirname(plugin 目录))`。

### 每个目录的边界

| 目录 | 放什么 | 不放什么 |
|---|---|---|
| `qmemory/core/` | 运行时代码（纯标准库） | 不写死路径、不读网络、不读用户数据 |
| `qmemory/plugin/` | DSH 插件薄壳（JS / yml / Python 安装器 / 展示元数据） | 不放业务逻辑（全部经 `qmemory gate/brief` 调 Python） |
| `qmemory/demo/` | 包内公开 Demo SQL + 说明（`qmemory demo` 加载） | 不放私有库、真实持仓、个人数据或运行期数据库 |
| `tests/` | `test_*.py`（一个模块一个文件）+ `_base.py` 基类 | 不放数据文件；一律 `:memory:` 或 `tempfile` |
| `bench/` | 基准语料与题集（JSONL） | 不放实现代码（实现在 `qmemory/core/bench.py`） |
| `docs/` | 设计、口径、对照、目录规划、benchmark 结果、静态 Demo | 不放会过期的运行数字（BENCHMARK.md 由命令生成） |
| `examples/` | 可运行脚本（不参与打包） | 不放库代码 |
| `templates/` | 领域种子（JSONL）+ 说明 | 不放「投资建议」类结论（只作格式示例） |
| `rust/qmemory_fast/` | 可选 Rust PyO3 扩展源码（显式构建；默认运行时不用） | 不要求默认安装、进主 wheel 或 CI 的 Python 测试 |

## 2. `qmemory/core/` —— 同目录、按职责分六层

| 层 | 模块 | 依赖方向（只能往下） |
|---|---|---|
| 存储 | `store.py` · `util.py` · `config.py` | 最底层：SQLite 十二张表（schema v6）+ 小工具 + 路径约定 |
| 星图 | `graph.py` | 只读 store：亮度 / 边权 / 星等 / 星座 / star_map |
| 回路 | `recall.py` · `embeddings.py` · `feedback.py` · `revise.py` · `verify.py` · `emerge.py` · `review.py` · `impact.py` · `archive.py` | 读写 store；review 是 verdict 唯一入口，impact 管 forward 传播与收口，archive 管保留/软删除，embeddings 管外部向量接口 |
| 量化 | `score.py` · `audit.py` · `bench.py` · `calibration.py` | 读 store + 回路 |
| 观察/接口 | `export.py` · `ui.py` · `ledger_ui.py` · `gate.py` · `views.py` · `scopes.py` · `jobs.py` · `admin.py` · `console_ui.py` · `sdk.py` · `trail.py` · `report.py` · `mcp.py` · `bundle.py` · `sync.py` · `ingest.py` | 读 store / 量化：兼容导出、星图 HTML、完整台账页、多域与项目注册/显式共享、注入文本、上下文视图/预算、本地管理 API、星云管理台、公开 SDK、审计台账、判断台账报告、MCP 协议、便携备份、历史同步、批量摄取 |
| 入口 | `cli.py` | 只做组装，不写业务规则；`ROOT` 向上三级 = 项目根 |

**命名约定**

- 模块：小写单词；一个模块一个职责（新增职责先想能不能进现有模块）
- 表：`nodes` / `edges` / `uses` / `asserts` / `candidates` / `findings` / `reviews` / `impacts` / `sources` / `evidence` / `outcomes` / `meta`
- 知识 key：`<域>.<slug>`（如 `inv.pb_percentile`、`learn.spaced_repetition`、`mem.as_of`）
- 测试：`tests/test_<模块>.py`，类 `Test<主题>`，方法 `test_<行为>`
- 派生文件（`.qmemory/`、`memory/`、`ui/index.html`、`ledger/index.html`）：永不当真源，可随时重建

**新增文件放哪（决策表）**

| 你要加的东西 | 放哪 |
|---|---|
| 新的记忆机制（如衰减/冲突/新回路） | `qmemory/core/<机制>.py` + `tests/test_<机制>.py` |
| 新的量化指标 | `qmemory/core/score.py`（`METRICS` 加公式）+ 测试 |
| 新的审计规则 | `qmemory/core/audit.py`（`RULES` 加一行）+ 测试 |
| 新的 CLI 子命令 | `qmemory/core/cli.py`（`build_parser` + `cmd_*`）+ `tests/test_cli.py` |
| 新的 DSH 插件钩子 | `qmemory/plugin/lib/index.js` |
| 新的 benchmark 题 | `bench/golden*.jsonl`（不动代码） |
| 新的领域种子 | `templates/<领域>/seed.jsonl` |
| 新的文档 | `docs/<主题>.md`，并在 README §10 建链接 |
| 可运行例子 | `examples/<名>.py` |

## 3. 运行期目录（**不入 git**，`.gitignore` 已覆盖）

| 路径 | 谁创建 | 说明 |
|---|---|---|
| `.qmemory/qMemory.db` | `qmemory init` / 首次任意命令 | **知识库唯一真源**（SQLite） |
| `.qmemory/qmemory_plugin.log` | 插件 | 插件运行日志 |
| `.qmemory/brief_sent.json` | 插件 | 每会话每天一次 brief 的幂等账 |
| `memory/` | `qmemory export --dir memory` | 导出观察目录（每节点一 `.md` + `INDEX.md` + `_star_map.json`），可重建、可 `import` 回灌 |
| `ui/index.html` | `qmemory ui -o ui/index.html` | 单文件静态星图，可重建 |

> 删除 `memory/` 或 `ui/` 不丢数据；删除 `.qmemory/qMemory.db` 才是真删库。

## 4. 测试目录（`tests/`）

详见 [`tests/README.md`](../tests/README.md)。要点：

- 31 个 `test_*.py`（一个模块一个文件）+ `_base.py`（内存库基类）+ `README.md` + `js/plugin.test.mjs`
- 只跑标准库：`python -m unittest discover -s tests`；`pytest -q` 等价（JS 侧 `node --test`）
- `test_structure.py` 守的正是本文件的约定：顶层目录、**包顶只有两个入口文件**、`core/` 34 模块、
  `plugin/` 在包内、pyproject entry point、文档齐全、`.gitignore` 覆盖运行期目录、benchmark 三件套在位
