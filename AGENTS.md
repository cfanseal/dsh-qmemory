<!-- qMemory:on -->
<!-- 本项目的**唯一**会话开关：dsh-plugin-qMemory 只认这一行；插件名换了也只改这里一处。 -->
<!-- 删掉这行 → 本项目的会话收不到「回想 + 规则」注入（qmemory CLI 仍可手动用）。 -->

# AGENTS · dsh-qMemory

本项目 = 一个「项目内记忆星图」。**知识真源只有一个**：`.qmemory/qMemory.db`（SQLite）；
`memory/` 目录只是 `qmemory export` 出来的**可观察视图**，可随时重建。

## 记忆怎么用（4 条）

- 查：`qmemory search "<问题>"` —— 只记 shown（展示），不涨 hits
- 写：`qmemory add "<claim>" --trigger "词1|词2" --as-of YYYY-MM-DD --falsified-by "<什么证据会证伪它>"`
- 用：`qmemory use <key> --outcome accepted` 或 `--outcome rejected`（采用 ≠ 展示）
- 验：`qmemory review-queue`（统一复核队列）· `qmemory review`（verdict 唯一入口）· `qmemory stat` · `qmemory audit`

## 四条纪律

1. 写知识**必填** `as_of` + `falsified_by`（逃生阀 `--no-falsified` 会留痕 `escape=1`）
2. **展示 ≠ 采用**：search 只加 shown；真用过才 `use`
3. 判断错了别删：`qmemory revise <key> --new-claim "…"`（旧版 `superseded`，亮度 ×0.3）
4. 到期断言/stale 节点要复核：`qmemory review-queue` → `qmemory review <key> --decision supported|falsified --evidence "…"`；`falsified` 只生成 open impacts，下游由人复核收口；`assert judge` 仅为兼容

## 入口

| 想干什么 | 命令 |
|---|---|
| 写一条判断 | `qmemory add "…" --trigger "…" --as-of … --falsified-by "…"` |
| 来源/证据 | `qmemory source add --title "…"` ｜ `evidence add KEY --source ID` ｜ `ingest FILE.jsonl` |
| 回忆 | `qmemory search "…"` ／ `qmemory gate "…"` |
| 连边 | `qmemory link A B --rel supports --strength 3` |
| 修订 | `qmemory revise K --new-claim "…" --note "…"` |
| 验证 | `qmemory assert add "…" --due YYYY-MM-DD --key K` → `qmemory review-queue` → `qmemory review K --decision supported\|falsified --evidence "…"` |
| 校准 | `qmemory calibration`（Brier/ECE） |
| 归档 | `qmemory archive K` ｜ `qmemory restore K` ｜ `qmemory delete K`（软删除） |
| 台账页 | `qmemory ledger -o ledger/index.html` |
| DSH 命令 | `/qmemory queue` ｜ `/qmemory report [--key K]` ｜ `/qmemory ledger` |
| MCP | `qmemory mcp`（默认只读；`--allow-write` 显式开放写工具） |
| 备份 | `qmemory bundle export --out qmemory-bundle.json` ｜ `bundle import --in …` |
| 同步 | `qmemory sync serve`（默认 127.0.0.1 + token；可选 `--tls-cert/--tls-key`）｜ `sync push/pull/status`（`--cafile/--insecure`；push 冲突需 `--force`） |
| 审计链 | `qmemory trail verify` ｜ `trail tail -n 20` |
| 向量 | `QMEMORY_EMBEDDER_CMD="python embed.py"`（stdin 文本 → stdout JSON 向量） |
| 量化 | `qmemory stat` ｜ `qmemory bench` |
| 审计 | `qmemory audit` ｜ `qmemory audit list` ｜ `qmemory audit waive <fid>` |
| 观察 | `qmemory export --dir memory` ｜ `qmemory ui -o ui/index.html` |

（细节全在 `README.md` 与 `docs/DESIGN.md`。）
