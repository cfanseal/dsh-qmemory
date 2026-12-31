# dsh-qMemory benchmark

> 由 `qmemory bench` 生成；可复跑，数据与脚本都在仓库内。

- 题数：10 ｜ 语料：36 条 ｜ 口径：`recall@k = expect key 出现在 top-k 的题数 / 总题数`

| 指标 | 值 |
|---|---|
| recall@1 | 90.0% |
| recall@3 | 100.0% |
| recall@5 | 100.0% |
| MRR | 0.950 |

复跑命令：

```bash
qmemory bench --corpus bench/corpus.jsonl --golden bench/golden_hard.jsonl
```
