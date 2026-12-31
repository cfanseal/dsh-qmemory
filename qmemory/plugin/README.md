# dsh-plugin-qMemory

qMemory 的 DSH 插件（宿主 + 客户端薄壳）：把项目的「回想 + 一条规则」注入每一轮，在会话首轮最多发一次当日简报；0.6 起还注册判断台账工具，并把注入渲染成可选的紧凑记忆条。
所有记忆逻辑都在 Python 侧，插件只负责路由、开关、注入、工具注册/审批和轻量日志。

正常注入仍写入会话日志（role=user、source.kind=qmemory；模型可见、回放/fork 完整），但：
Host 用非 `user` 来源，所以它不会进入 Chat 的待处理 steering 列表（思考期间也不会冒气泡）；
`client.js` 再用 Conversation 的 `exclusive` 事件定义隐藏已经进入对话的正常注入消息（兼容旧日志里的
`source.kind=user` + 前缀）。子进程失败提示是诊断信息，仍用 `source.kind=user`，所以会显示。

0.6 的注入 source 带 `metadata`（refs / due / impacts / version / form）。默认 `showTurnBar=actionable`：
仅当 `due` 或 `impacts` 非空时，`client.js` 把该注入渲染成一条紧凑记忆条；`always` 总是显示，`off` 不显示。
它不会恢复原始用户气泡，日志与模型历史仍保留注入原文。

## 要求

- DSH `^0.4.0-rc.2`（`engines.dsh`）
- Python 3.11+，并且会话项目能运行 `python -m qmemory`（或矩阵里配置的解释器）
- 项目 `AGENTS.md` 带 `<!-- qMemory:on -->` 才会启用（只认会话 cwd 向上最近的 AGENTS.md）

## 安装

- **Plugin Manager**：DSH 插件页 → Add plugin → 选本目录（`qmemory/plugin`）；安装后保持该行启用。
- **脚本**：`python qmemory/plugin/install.py --profile <profile>`；另有 `--list` / `--dry` / `--disable` / `--enable` / `--uninstall`。
- 安装或改配置后，在插件页重新启用该行即可触发 profile 重组；脚本安装方式需要重启宿主。

## 配置

| 键 | 默认 | 说明 |
|---|---|---|
| `enabled` | `true` | 插件内总开关（插件行自身的开关仍然优先） |
| `python` | `python` | 运行 qmemory 的 Python 可执行文件 |
| `root` | `""` / 安装器写入的项目路径 | 只作启动日志的回退目录；`.` 或空表示不写。**无 cwd 的会话不注入**，它不是注入兜底 |
| `gate` | `true` | 每轮注入回想与规则 |
| `brief` | `true` | 每会话每个本地日最多注入一次简报 |
| `inject` | `true` | 允许自动注入记忆消息（关掉后不再注入，也不再发失败提示） |
| `jobTick` | `true` | 会话活跃时触发到期的 qmemory jobs |
| `gateEveryMs` | `1500` | 同一会话内两次 gate 的最小间隔（按会话计，不跨会话节流） |
| `jobTickMs` | `60000` | 两次 job tick 的最小间隔 |
| `timeoutMs` | `8000` | 每个 qmemory 子进程的超时；首轮最多 brief/gate/job tick 三次 |
| `gateMaxTokens` | `0` | 注入 gate 文本的近似 token 预算；0 关闭（只受 900 字上限） |
| `showTurnBar` | `actionable` | 紧凑记忆条：`actionable`（仅 due/impacts 非空时）、`always`、`off` |
| `writePolicy` | `ask` | 写工具审批：`ask`（默认，DSH tools/pre-execute ask）或 `direct`（显式 opt-in，有风险） |

## 运行期状态

- 日志：`<项目根>/.qmemory/qmemory_plugin.log`
- 简报去重：`<项目根>/.qmemory/brief_sent.json`
- 回合记忆栏：`<项目根>/.qmemory/gate_last.json`（由 `qmemory gate` 写）

项目根按 qmemory 自己的规则找：向上最近的、含 `.qmemory/scope.json` 或 `.qmemory/qMemory.db` 的目录；
找不到时就是会话 cwd。

brief 只在注入成功后写去重记录；子进程失败会在本会话注入一条一次性提示（同会话、同命令、同错误不重复），
详细原因仍在项目日志里。若会话没有 cwd，或最近的 AGENTS.md 没有开关标记，插件按设计静默不启用。

`client.js` 只隐藏 `source.kind === "qmemory"`（或旧版 `user`）且正文以「【qMemory 注入（自动·非用户提问）】」
开头的正常注入消息；失败提示不在隐藏范围。它只作用于 Chat target，Trajectory 等其他视图可能仍能看到原始消息。

## 判断台账工具（0.6 核心 + 0.7/0.9 扩展）

Host 侧在 `ctx.tools` 注册 13 个工具，均以异步子进程执行 `python -m qmemory ... --json`，不经过 shell：

| 工具 | 读/写 | 默认审批 | 说明 |
|---|---|---|---|
| `qmemory_search` | 读 | 否 | 检索判断，返回 key/claim/verdict/falsifier/due/score/via |
| `qmemory_get` | 读 | 否 | 节点 + 边/断言/最近复核/影响 |
| `qmemory_review_queue` | 读 | 否 | 到期断言/stale/open impacts/孤儿断言 |
| `qmemory_add` | 写 | **是** | 必填 claim/as_of/falsified_by；可带 confidence |
| `qmemory_review` | 写 | **是** | verdict 唯一入口；含 reopen / due_after / assert_id |
| `qmemory_revise` | 写 | **是** | 默认迁移 pending asserts；`new_proposition` 才 void |
| `qmemory_use` | 反馈 | 否 | 只写 uses，不改 verdict |
| `qmemory_audit` | 读 | 否 | audit findings + open impact 计数 |
| `qmemory_report` | 读 | 否 | Markdown/JSON 审计报告，可 redact |
| `qmemory_calibration` | 读 | 否 | Brier/ECE 置信度校准 |
| `qmemory_archive` | 写 | **是** | 归档节点（pending asserts 置 void） |
| `qmemory_restore` | 写 | **是** | 恢复归档节点 |
| `qmemory_delete` | 写 | **是** | 软删除（留痕，可 restore） |

写工具的 `tools/pre-execute` 审批由本插件在 Host 侧强制（默认 `ask`；不依赖系统提示）。审批被拒或不可用时
DSH 不会调用工具 body，因此不会产生写副作用。`writePolicy=direct` 只应在单用户本地显式配置。

## DSH 会话命令

插件还注册人类命令 `/qmemory`（由 `commands` 服务提供）：

- `/qmemory queue`：`qmemory review-queue`（复核队列）
- `/qmemory report [--key K]`：`qmemory report --format md`（审计报告）
- `/qmemory ledger`：`qmemory ledger -o ledger/index.html`（生成完整判断台账页）

命令由人触发，不属于模型工具，不需要 DSH 工具审批；子进程仍是异步的，并受 `timeoutMs` 限制。

## 限制

- gate/brief/job tick 仍是同步调用，每次最多阻塞 `timeoutMs`；首轮可能依次跑 brief、gate、job tick，
最坏约 `3 × timeoutMs`（默认 24 秒）。十三个 DSH tools 全部是异步子进程；超时返回结构化错误，不阻塞 Host。
- 注入以 user 角色消息写入会话日志，`source.kind=qmemory`，前缀是「【qMemory 注入（自动·非用户提问）】」；
  Client 半壳只隐藏 Chat 视图里的正常注入气泡，不删除日志/模型历史。旧版 `user` 来源的带前缀消息也会被隐藏。
- 多域（profile / shared / harness）仍由 qmemory 自己按 `scope.json` / 环境变量决定，插件不扩展其权限。
- 紧凑记忆条显示在 Chat 中，但不提供点击操作；完整判断台账页面属于 0.7。
