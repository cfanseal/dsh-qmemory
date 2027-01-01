# 与 dsh-mnemon 的 16 维对照（设计目标，不是第三方评测）

> **来源与性质**：mnemon 的分数来自 **2026-12-29 / 12-30 的内部审计稿**
> （《四家记忆管理对比》《修订后 Brain3.8 vs 业界》，基线 `dsh-mnemon 1.0.8`：793 文件 / 19 子包 / 16 维均分 7.13，R03 复算）。
> qMemory 一列是**设计目标 / 自评**（按 `docs/DESIGN.md` 的落地程度打的估计），**不是**由 mnemon 作者或第三方复评的结果。
> 对外表述时请按「设计目标」引用，不要写成「已证明超过」。

## 16 维对照

| 维 | mnemon 1.0.8（审计稿） | qMemory 目标 | 怎么做到 / 为什么让 |
|---|---:|---:|---|
| 1 抽象/架构 | 9 | 7.5 | 不拼抽象：一个包 `qmemory/` + 模块化 + 2 个可选模板（换分） |
| 2 分层 | 9 | 7 | 不做 runtime/docs/spaces 多层：judgment / node / doc 收敛为 `nodes.kind` |
| 3 注入预算 | 9 | 6.5 | 不做不可变 View：gate ≤900 字 / brief ≤500 字 + 亮度和截断 |
| 4 写入治理 | 8 | 8 | 必填 `as_of` + `falsified_by` + 逃生阀 `escape_flag` 留痕 + 冲突提醒 |
| 5 检索召回 | 6 | **9** | 多信号（词面 + 边遍历 + 亮度 + 可选 embedding）· `parts` 可拆开看 |
| 6 反馈 | 4 | **9.5** | 展示 ≠ 采用 · 采用准确率 · 判对准确率（`feedback` + `score`） |
| 7 验证/证伪/时效 | 2 | **9.5** | `falsified_by` + `as_of` + 到期断言判 true/false 回写 `verdict` |
| 8 遗忘/归档 | 6 | 7 | hits×0.95/周 · recency 半衰期 30 天 · `stage=retired` 降权 |
| 9 冲突/修订 | 6 | 6.5 | 张力边 + `revise`（新版 supersedes 旧版）· 冲突只提醒 |
| 10 溯源/审计 | 7 | **9.5** | `qmemory audit` 13 条规则 + findings 台账 + `review`/`report` 判断台账证据链 + `export` 每节点一 md |
| 11 同步/多机 | 8 | 3 | **不做**（边界） |
| 12 扩展/生态 | 9 | 4 | **不做** 多 Provider SDK（边界） |
| 13 可观测 | 9 | 8.5 | `qmemory ui` 静态星图（亮度/边色/点击看证据链）+ `qmemory stat` |
| 14 安全/权限 | 8 | 6 | 本地单机单文件，边界内不做授权模型 |
| 15 工程化 | 9 | 8 | 256 个单测 · 可复跑 bench · 确定性 fid · 幂等扫描 |
| 16 简单/成本 | 5 | 8 | 一个 SQLite + 0 第三方依赖 + 单文件包 |

**打法**：不跟它拼 1/2/3/11/12（抽象 / 分层 / 预算 / 同步 / 生态）—— 这 5 维让给它；
专打 5/6/7/10（检索 / 反馈 / 验证 / 审计）—— 这 4 维它在审计稿里是 2~7，qMemory 的主机制就落在这四处。

> 上表 16 个数均为**人为打分**（0–10），不具备统计显著性；它表达的是取舍，不是结论。
> 可复跑的客观数字只有 benchmark（`qmemory bench`）。

## 2026-12-31 公共信息核对（当前版本，不沿用旧分）

> dsh-mnemon 的 16 维分只对应**内部审计的 1.0.8**。截至 2026-12-31，npm 最新是
> **1.0.12**；下面只列公开能力，不给新版编造分数。来源：
> [npm registry](https://registry.npmjs.org/dsh-mnemon/latest)、
> [GitHub README](https://github.com/omdsh-dev/dsh-mnemon/blob/main/README.md)。

| 维度 | dsh-mnemon 1.0.12（公开信息） | qMemory 当前 |
|---|---|---|
| 定位 | 通用、可组合的记忆平台 | 单项目为主的可验证知识台账 |
| 记忆分层 | Runtime memory（每轮常驻）+ Project Documents + Memory Spaces，按需检索 | project / shared / profile / harness 四域 + 星图；每轮 gate + brief |
| 注入/可见性 | 运行时记忆每轮注入；文档与空间按需读；提供 Memory System、回合记忆条、回复下“存入记忆” | 每轮 gate/brief 自动注入；Client 半壳在 Chat 隐藏正常注入气泡；DSH 内还没有原生记忆页面/回合栏 |
| 工具/自动化 | 记忆工具、摘要/去重、后台复盘、技能自进化与回测 | CLI + `qmemory serve` 管理台；没有注册 DSH 记忆工具、自动采集或技能复盘 |
| 验证/治理 | 记忆写入、修订、技能回测；没有以“可证伪”为核心的节点级闭环 | 必填 `as_of` + `falsified_by`、verdict、复核状态机与 reopen、到期断言、forward 影响传播与人工收口、revise/supersedes、shown≠use、16 指标 + Brier 校准、outcomes 结果/复盘、归档/软删除、审计报告 |
| 扩展/同步 | 8 个 Provider、策略组合、Git 同步/核对、ZIP 备份、技能市场、SDK | 边界内不做同步/多 Provider；单一 SQLite、零第三方运行时依赖 |
| 分发/成熟度 | npm 1.0.12、插件市场、完整 UI、团队与发布节奏 | 本地 link 安装、单作者、版本 1.0.0；判断台账、DSH tools/审批/命令、完整台账页、MCP/bundle、sources/evidence、自然键 upsert、公开 SDK/HTTP Client、本机项目注册/显式共享、深色星云管理台、结果复盘、脱敏 Demo SQL 与 `qmemory demo` |
| 工程证据 | 公开仓库有 `verify`、类型检查、单测与 e2e 验证脚本；npm 包 97 文件、2.85MB（未压缩） | 256 Python 测试 + 17 JS 测试；bench 36 题 recall@1/3 100%，hard 10 题 recall@1 90% / recall@3 100% / MRR 0.950（自带回归集） |
| 最适合 | 想让 DSH 原生拥有分层、可见、可扩展、可同步记忆的用户 | 做研究/学习/投研笔记，要求结论可证伪、可修订、可审计、可量化的人 |

**结论**：作为通用的 DSH 记忆平台，dsh-mnemon 1.0.12 明显更完整；它在可见性、按需检索、扩展生态、同步和产品化上领先，不应拿旧审计稿的低分自嗨。qMemory 的差异点是
**知识质量治理**（证伪、时效、采用反馈、审计与量化）和**本地轻量**；它不打算在 Provider、同步、技能市场和 UI 完整度上跟 mnemon 正面竞争。两者不是同一个赛道，选型时优先看你要的是“通用记忆基础设施”还是“可审计的项目判断台账”。
