# qMemory 0.9.5 · R11 审计证据包

| 项 | 值 |
|---|---|
| 版本 | 0.9.5（tag v0.9.5） |
| 基线 | R06 实测 **7.25 / 10**（0.5.0 · 149 tests） |
| 当前自评 | **约 8.58 / 10**（16 维，见下表） |
| 阶段目标 | 8.6 / 10 = 137.6 / 160 |
| 说明 | 自评不是审计结论；官方分需 R11 或独立审计复评 |

## 1. 可复跑证据

```bash
python -m pytest -q                         # 225 passed
node --test tests/js/plugin.test.mjs        # 17 pass
python -m qmemory bench                     # 36 题：recall@1/3 100%, MRR 1.000
python -m qmemory bench --golden bench/golden_hard.jsonl
# 10 题：recall@1 90%, recall@3 100%, MRR 0.950
ruff check qmemory                          # pass（高信号 E9/F）
mypy                                        # pass
python -m build --wheel --outdir dist       # 0.9.5 wheel
```

- DSH 实机：插件已重载；当前 Agent 实机工具列表确认 13 个 `qmemory_*` 工具；
  Client slot `qmemory-hidden-injection` / `qmemory-memory-bar` 为 active；
  `/qmemory` 命令由 JS 测试覆盖注册与 queue/report/ledger。
- 未完成：CUA 访问被拒，未做审批弹窗/记忆条点击式验收；不宣称该项实机通过。

## 2. 自评 16 维

| # | 维度 | R06 | 0.9.5 自评 | 证据 |
|---|---|---:|---:|---|
| 1 | 架构/抽象 | 7.0 | 8.0 | `views.Source` / `RRFStrategy`、provider 接口、模块分层 |
| 2 | 分层 | 7.5 | 8.6 | 四域 + 复核/影响/归档/报告/同步/MCP 边界 |
| 3 | 注入与预算 | 7.0 | 8.5 | `--max-tokens`、`gateMaxTokens`、`approx_tokens`、Source/Strategy |
| 4 | 写入治理 | 7.5 | 8.7 | schema v4、review 唯一入口、审批、归档/软删除 |
| 5 | 检索召回 | 8.0 | 8.8 | embedding provider、RRF、bench 未退化 |
| 6 | 反馈信号 | 9.0 | 9.5 | shown≠use、use 对错、Brier/ECE 校准 |
| 7 | 验证/证伪/时效 | 9.0 | 9.7 | review 状态机、reopen、effective due、impact |
| 8 | 遗忘/归档 | 6.5 | 8.6 | archive/restore/delete、schema v4、报告保留 |
| 9 | 冲突/修订 | 7.0 | 8.8 | revise 迁移、new_proposition、revised impacts |
| 10 | 溯源/审计 | 9.0 | 9.7 | 13 规则、reviews/impacts 全正文、report redact、trail verify |
| 11 | 同步/多机 | 2.0 | 5.0 | bundle、HTTP sync、token、TLS、冲突 409；仍非 CRDT |
| 12 | 扩展/生态 | 4.5 | 6.5 | MCP、bundle、13 DSH tools、`/qmemory` 命令；无 SDK/市场 |
| 13 | 可观测/UI | 8.5 | 9.5 | 管理台、`/ledger`、离线判断台账页、记忆条、`/qmemory` |
| 14 | 安全/权限 | 7.0 | 9.0 | Host 侧写审批、MCP 默认只读、token/TLS、审计链校验 |
| 15 | 工程化 | 8.5 | 9.6 | 225 Python + 17 JS、ruff/mypy/wheel/CI、迁移/事务测试 |
| 16 | 简单/成本 | 8.0 | 7.8 | 仍零运行时依赖、单 SQLite；模块变多 |

合计约 **137.3 / 160 → 8.58 / 10**。

## 3. 审计关注点

1. 本版仍未实现 CRDT/自动冲突合并；同步是单文件 bundle + LWW/显式 force + 冲突拒绝。
2. DSH 原生完整台账**页面**未实现；已有离线 HTML、管理台 `/ledger`、`/qmemory` 命令和紧凑记忆条。
3. Host 写工具的 `tools/pre-execute` ask 已有代码与单测；真实 UI 的拒绝/批准点击未在本会话验证。
4. 8.6 是否成立由 R11 判定；本文件的自评只用于把证据、差距和复跑命令放在一处。

## 4. 建议审计附加项

- R11 按 A1–A25 + B1–B10 复跑；
- 对 0.7 schema v4 迁移和 readonly v3 报错做破坏性复测；
- 对 MCP 写边界、sync token/TLS、push 冲突、trail 篡改用例做独立探针；
- 按 R06 同一 16 维尺子给出正式新分。
