# dsh-plugin-qMemory

qMemory 的 DSH 插件（宿主 + 客户端薄壳）：把项目的「回想 + 一条规则」注入每一轮，并在会话首轮最多发一次当日简报。
所有记忆逻辑都在 Python 侧，插件只负责路由、开关、注入和轻量日志。

正常注入仍写入会话日志（role=user、source.kind=qmemory；模型可见、回放/fork 完整），但：
Host 用非 `user` 来源，所以它不会进入 Chat 的待处理 steering 列表（思考期间也不会冒气泡）；
`client.js` 再用 Conversation 的 `exclusive` 事件定义隐藏已经进入对话的正常注入消息（兼容旧日志里的
`source.kind=user` + 前缀）。子进程失败提示是诊断信息，仍用 `source.kind=user`，所以会显示。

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

## 限制

- qmemory 子进程目前是同步调用。每次调用最多阻塞 `timeoutMs`；首轮可能依次跑 brief、gate、job tick，
  最坏约 `3 × timeoutMs`（默认 24 秒）。
- 注入以 user 角色消息写入会话日志，`source.kind=qmemory`，前缀是「【qMemory 注入（自动·非用户提问）】」；
  Client 半壳只隐藏 Chat 视图里的正常注入气泡，不删除日志/模型历史。旧版 `user` 来源的带前缀消息也会被隐藏。
- 多域（profile / shared / harness）仍由 qmemory 自己按 `scope.json` / 环境变量决定，插件不扩展其权限。
