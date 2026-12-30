# 目录规划（STRUCTURE）

> 本文件是「东西该放哪」的规则书；`tests/test_structure.py` 会在单测里守这些约定。
> 原则：**一个公开包 + 六个支撑目录 + 三个运行期目录（不入库）**。

## 1. 顶层布局

```
qMemory/
├── qmemory/              # ① 源码：唯一的 Python 包（0 第三方依赖）
├── tests/                # ② 单元测试（标准库 unittest；pytest 亦可）→ tests/README.md
├── bench/                # ③ benchmark 数据：corpus / golden / golden_hard（+ README）
├── docs/                 # ④ 设计与口径：DESIGN / METRICS / COMPARISON / STRUCTURE / BENCHMARK
├── examples/             # ⑤ 可运行例子：quickstart.py / load_seed.py
├── templates/            # ⑥ 领域模板：investing/seed.jsonl（可选加载）
├── plugin/               # ⑦ DSH 薄壳插件：cordis.patch.yml / package.json / lib/index.js / install.py
├── .github/workflows/    # CI：unittest + bench（Python 3.11 / 3.12）
├── README.md             # 入口文档（安装 / 用法 / benchmark / 对照）
├── AGENTS.md             # 给 agent 的一页：一行开关 + 四条纪律 + 命令表
├── LICENSE               # MIT（quickstudy / Thomas Yang）
├── pyproject.toml        # 打包配置（entry point: qmemory = qmemory.cli:main）
├── .gitignore            # 运行期数据（.qmemory/ · memory/ · *.db）不入库
└── .gitattributes        # 行尾统一 LF
```

### 每个目录的边界

| 目录 | 放什么 | 不放什么 |
|---|---|---|
| `qmemory/` | 运行时代码（纯标准库） | 不写死路径、不读网络、不读环境里的用户数据 |
| `tests/` | `test_*.py`（每个模块一个文件）+ `_base.py` 基类 | 不放数据文件；一律 `:memory:` 或 `tempfile` |
| `bench/` | 基准语料与题集（JSONL） | 不放实现代码（实现在 `qmemory/bench.py`） |
| `docs/` | 设计、口径、对照、目录规划、benchmark 结果 | 不放会过期的运行数字（运行数字写在 BENCHMARK.md，由命令生成） |
| `examples/` | 可运行脚本（不参与打包） | 不放库代码 |
| `templates/` | 领域种子（JSONL）+ 说明 | 不放「投资建议」类结论（只作格式示例） |
| `plugin/` | DSH 插件薄壳（JS/yml/Python 安装器） | 不放业务逻辑（全部经 `qmemory gate/brief` 调 Python） |

## 2. 源码层（`qmemory/`）—— 同目录、按职责分六层

| 层 | 模块 | 依赖方向（只能往下） |
|---|---|---|
| 存储 | `store.py` · `util.py` · `config.py` | 最底层：SQLite 七张表 + 小工具 + 路径约定 |
| 星图 | `graph.py` | 只读 store：亮度 / 边权 / 星等 / 星座 / star_map |
| 回路 | `recall.py` · `feedback.py` · `revise.py` · `verify.py` · `emerge.py` | 读写 store |
| 量化 | `score.py` · `audit.py` · `bench.py` | 读 store + 回路 |
| 观察 | `export.py` · `ui.py` · `gate.py` | 读 store / 量化：导出、星图 HTML、插件注入文本 |
| 入口 | `cli.py` · `__main__.py` · `__init__.py` | 只做组装，不写业务规则 |

**命名约定**

- 模块：小写单词；一个模块一个职责（新增职责先想能不能进现有模块）
- 表：`nodes` / `edges` / `uses` / `asserts` / `candidates` / `findings` / `meta`
- 知识 key：`<域>.<slug>`（如 `inv.pb_percentile`、`learn.spaced_repetition`、`mem.as_of`）
- 测试：`tests/test_<模块>.py`，类 `Test<主题>`，方法 `test_<行为>`
- 派生文件（`.qmemory/`、`memory/`、`ui/index.html`）：永不当真源，可随时重建

**新增文件放哪（决策表）**

| 你要加的东西 | 放哪 |
|---|---|
| 新的记忆机制（如衰减/冲突/新回路） | `qmemory/<机制>.py` + `tests/test_<机制>.py` |
| 新的量化指标 | `qmemory/score.py`（`METRICS` 加公式）+ 测试 |
| 新的审计规则 | `qmemory/audit.py`（`RULES` 加一行）+ 测试 |
| 新的 CLI 子命令 | `qmemory/cli.py`（`build_parser` + `cmd_*`）+ `tests/test_cli.py` |
| 新的 benchmark 题 | `bench/golden*.jsonl`（不动代码） |
| 新的领域种子 | `templates/<领域>/seed.jsonl` |
| 新的文档 | `docs/<主题>.md`，并在 README §10 建链接 |
| 可运行例子 | `examples/<名>.py` |

## 3. 运行期目录（**不入 git**，`.gitignore` 已覆盖）

| 路径 | 谁创建 | 说明 |
|---|---|---|
| `.qmemory/qmemory.db` | `qmemory init` / 首次任意命令 | **知识库唯一真源**（SQLite） |
| `.qmemory/qmemory_plugin.log` | 插件 | 插件运行日志 |
| `.qmemory/brief_sent.json` | 插件 | 每会话每天一次 brief 的幂等账 |
| `memory/` | `qmemory export --dir memory` | 导出观察目录（每节点一 `.md` + `INDEX.md` + `_star_map.json`），可重建、可 `import` 回灌 |
| `ui/index.html` | `qmemory ui -o ui/index.html` | 单文件静态星图，可重建 |

> 删除 `memory/` 或 `ui/` 不丢数据；删除 `.qmemory/qmemory.db` 才是真删库。

## 4. 测试目录（`tests/`）

详见 [`tests/README.md`](../tests/README.md)。要点：

- 14 个 `test_*.py`（一个模块一个文件）+ `_base.py`（内存库基类）
- 只跑标准库：`python -m unittest discover -s tests`；`pytest -q` 等价
- `test_structure.py` 守的正是本文件的约定：顶层目录齐全、包内模块不缺、文档齐全、`.gitignore` 覆盖运行期目录、benchmark 三件套在位
