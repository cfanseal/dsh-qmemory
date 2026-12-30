# 投研领域模板（可选）

`seed.jsonl` 是一组「投研项目」的初始纪律条目，演示 qMemory 的推荐写法：

- **claim** 写一句可判断对错的话
- **trigger** 写检索线索（行业 / 指标 / 场景词）
- **as_of** 写时效
- **falsified_by** 写「什么证据会证伪它」

## 怎么加载

```bash
python examples/load_seed.py templates/investing/seed.jsonl --db .qmemory/qmemory.db
```

加载后：

```bash
qmemory search "复盘"
qmemory stat
```

> 这些条目是**示例格式**，不是投资建议；请按自己的体系改写后再使用。
