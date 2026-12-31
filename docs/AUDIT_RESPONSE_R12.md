# qMemory 0.10.1 · R12 修复记录

| 项 | 值 |
|---|---|
| 基线 | `v0.10.0`（提交 `0123167`） |
| 修复版本 | `0.10.1` |
| schema | v5（未升 schema；QM-77 采用审计允许的 reason 标记方案） |
| 日期 | 2027-01-01 |

## 逐条关闭

| 编号 | 问题 | 修复 | 回归测试 |
|---|---|---|---|
| QM-76 | reopen 不带 `--assert` 时，节点已判 false 的断言留在 false | `review.apply_review` 在无 `assert_id` 的 reopen 中，把该 key 的所有 `status='false'` 断言恢复为 `pending`，清空 `judged_at`；review 历史不动 | `tests/test_ledger.py::TestReview::test_reopen_without_assert_resets_false_asserts` |
| QM-77 | delete 与 archive 在自定义 reason 下不可区分 | delete 的 `archive_reason` 默认 `deleted`，带 reason 时固定写 `deleted: <reason>`；archive 保持原 reason | `tests/test_archive_calibration.py::TestArchive::test_archive_and_delete_are_distinguishable`；JS 工具测试同步期望 |
| QM-78 | source 幂等键含可变字段；evidence 幂等键含 locator 却不含 weight | source 自然键：URL，或无 URL 时 `title|publisher|published_at`；evidence 自然键：`node|source|stance|quote`。可变字段只在显式传入时 upsert，省略保留旧值 | `tests/test_evidence.py::TestSourcesEvidence::test_source_natural_key_upserts`、`test_evidence_natural_key_upserts_locator_weight_note` |
| QM-79 | export/import 丢 sources/evidence | 节点 md 增加 `## 证据`；export 写 `sources.jsonl` / `evidence.jsonl`；import 按旧 source id 映射回灌，旧导出无 sidecar 兼容 | `tests/test_export_ui.py::TestExport::test_export_import_sources_evidence_roundtrip`、`test_import_old_export_without_sidecars` |

## 复跑

- Python：**238 passed**（含 JS 用例）
- 单独 JS：**17 pass**
- ruff：通过
- mypy：36 个源文件通过
- wheel：`dsh_qmemory-0.10.1-py3-none-any.whl`
- benchmark：36 题 recall@1/3 **100% / 100%**；hard 10 题 **90% / 100%**、MRR **0.950**

## 关于 R12 的 export 探针

`probe_r12.py` 在第 6 步模拟 v4 迁移时执行了 `DROP TABLE evidence; DROP TABLE sources`，随后第 8 步才做 export 检查。该顺序会先清空两表，因此 `export_md_has_source` / `export_md_has_quote` 与 export 实现无关地变成 false。

按“先写来源/证据 → export”的干净顺序复跑，得到：

```text
export_md_has_source=True
export_md_has_quote=True
sources_jsonl=True
evidence_jsonl=True
```

## 分数口径

R12 官方分 **8.31** 对应的仍是 **0.10.0 / v0.10.0**。0.10.1 是 R12 修复版，尚未重新审计；本文件不宣称新的官方分。
