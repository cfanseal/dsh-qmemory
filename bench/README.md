# benchmark 数据说明

三个文件，随仓库开源，任何人都能重算：

| 文件 | 是什么 | 条数 |
|---|---|---:|
| `corpus.jsonl` | 语料：每行一个知识节点（key / kind / title / claim / body / trigger / as_of / falsified_by） | 36 |
| `golden.jsonl` | 基准题：`{id, query, expect:[key...]}`（投研 / 学习 / 创意三领域） | 36 |
| `golden_hard.jsonl` | 换说法的 harder 题（不用原词） | 10 |

## 复跑

```bash
python -m qmemory bench                                   # 36 题
python -m qmemory bench --golden bench/golden_hard.jsonl  # 10 题 hard
python -m qmemory bench --out docs/BENCHMARK.md           # 写 markdown
```

口径：

```
recall@k = expect key 出现在 top-k 的题数 / 总题数
MRR      = 平均(1 / 第一个命中的名次)
```

## 当前结果（2026-12-30）

见 `docs/BENCHMARK.md` 与 `docs/BENCHMARK_hard.md`。

## 诚实说明

- 这是**项目自带的小型回归基准**：语料是示例性的方法/纪律条目（非第三方数据、非投资建议）。
- 它衡量的是**检索回归**（改代码后 recall 有没有掉），**不代表**模型记忆能力的绝对水平。
- 题目与语料同源，因此 recall@1 很高；`golden_hard.jsonl` 用换说法降低词面重合，用来观察更真实的排序表现。
- 若要对外比较，请引用「goals / 设计目标」而不是把它与第三方 benchmark（如 LoCoMo / LongMemEval）直接对比。
