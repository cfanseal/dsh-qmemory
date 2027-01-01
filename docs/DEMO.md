# qMemory Demo · 1.0.0

`qmemory demo` 会加载包内自带的脱敏 SQL，启动一个**独立的本地管理台**，用来直接看
qMemory 的真实界面、星图和判断台账字段。

```bash
qmemory demo                 # 加载到 ~/.qmemory/demo/demo.db，默认打开浏览器
qmemory demo --prepare-only  # 只准备 demo 数据库，不启动管理台
```

默认端口是 `8767`，被占用时自动顺延；实际地址会打印在终端。Demo 不注册到
`~/.qmemory/projects.db`，也不读写当前项目的 `.qmemory/qMemory.db`。

![qMemory 静态 Demo 管理台总览](screenshots/console-demo-1.0.png)

## 1. 库里有什么

| 数据 | 数量 | 说明 |
|---|---:|---|
| 节点 | 89 | 74 条通用投研/方法条目 + 15 条 qMemory 平台与模板条目 |
| 边 | 386 | 语义 / 张力 / 待解 / 共现 |
| 采用（uses） | 3 | accepted / rejected 都有，用于看「展示 ≠ 采用」 |
| 待复核断言（asserts） | 1 | 到期断言在复核队列里 |
| 证据 / 结果 | 0 | 不伪造 sources、evidence、outcomes |

节点正文：74 条投研/方法条目的正文全部清空，只保留标题、claim、trigger、entities、
证伪条件和边；15 条平台/模板条目保留短正文。

Demo 的「结果复盘」页默认是空的，因为真实记忆库里没有结果记录。可以自己添加一条
`outcome` 看页面变化，但不要把示意数据当成业绩记录。

## 2. 隐私与脱敏

- 不包含**实际持仓、账户、资金、成本价、套牢仓**等信息；
- 不包含个人姓名、飞书/微信/邮箱、私有 URL、内部提示词或工程日志；
- 原文中带 `private` 标签的节点全部排除；
- 投研条目只取通用原则、方法和事实（`E/P/M/F` 前缀），不做整库原样搬迁；
- 真实条目的 `body` 全部清空，边上的 `evidence` 也不带原文；
- Demo 标记：`meta.demo_version=1.0.0`、节点 `origin=demo:research` /
  `demo:qmemory`、`scope=project`。

## 3. 从哪里来

数据由维护者本机的两个私有库生成：

1. 一份真实投研记忆库（已转成 qMemory schema v6）——只取
   `E-` / `P-` / `M-` / `F-` 前缀，并排除个人信息、持仓条目、内部工程条目；
2. 当前 qMemory 项目库——只取 `qm.*` 与 `tpl.inv.*`，并去掉一条带仓位措辞的模板。

合成后的 SQL 由 `sqlite3.iterdump()` 生成，打包在
[`qmemory/demo/qmemory-demo.sql`](../qmemory/demo/qmemory-demo.sql)。加载 SQL 时使用
临时文件再原子替换，避免留下半个库。

## 4. 命令选项

| 选项 | 作用 |
|---|---|
| `--reset` | 忽略已有 demo，强制从 SQL 重载 |
| `--prepare-only` | 只加载，不启动管理台（测试/脚本用） |
| `--no-open` | 不自动打开浏览器 |
| `--port 8767` | 指定起始端口；占用时自动顺延 |
| `--host 127.0.0.1` | 绑定地址；默认只绑本机 |
| `--read-only` | 管理台只读 |
| `--db PATH` | 使用别的 demo SQLite 路径 |
| `--detach` | 后台启动，不占当前终端（不自动开浏览器） |
| `--stop` | 停止 `--detach` 启动的 demo 管理台 |

> `qmemory demo --detach` 之后，用 `qmemory demo --stop` 停止；不要用普通
> `qmemory serve --stop` 去停另一个库的服务。

## 5. 打开后看什么

管理台里可以直接查看：

- **总览**：节点/边/采用/断言计数、星图健康度、投研台账体检；
- **星图**：拖拽节点、滚轮缩放、点空白/Esc 清除高亮，节点拖动时连线会拉长；
- **记忆库**：按 kind / 状态 / 标签过滤，打开节点抽屉；
- **结果复盘**：记录收益、基准、alpha、回撤、催化剂；
- **复核**：到期断言与 open impacts；
- **来源证据**：source / evidence 管理；
- **项目与共享**：注册项目、显式 shared/profile；
- **系统 / API**：版本、库路径、只读状态与 API 入口。

Demo 的节点里没有 sources / evidence / outcomes 行，因此相关计数为 0、结果页为空，
这是数据事实，不是页面错误。

## 6. 无需安装的静态 Demo

不想装 Python 或跑本地服务时，直接打开
[qMemory 静态 Demo](https://cfanseal.github.io/dsh-qmemory/demo/)。

- 这是 **docs/demo/index.html 单文件**：同一套 89 节点 / 386 条边数据，内嵌 API 响应，
  用一个只读 fetch shim 替代后端；
- 总览、星图（拖拽/缩放/清除高亮）、记忆库筛选、节点抽屉、复核、
  项目页、系统页都能用；
- 写操作已隐藏，`/api` POST 在静态页里只会返回只读错误；
- 只显示 Demo 空间，不包含维护者其他已注册项目的路径或名称；
- 结果复盘页仍为空（Demo 没有 outcomes），这与本地 `qmemory demo` 一致；
- 首页星图是交互示意；真实 89 节点控制台由这里的静态 Demo 提供。

静态页源文件是 [`docs/demo/index.html`](https://github.com/cfanseal/dsh-qmemory/blob/main/docs/demo/index.html)。
