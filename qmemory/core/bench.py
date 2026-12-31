# -*- coding: utf-8 -*-
"""benchmark：读 corpus + golden → 临时内存库 → recall@k / MRR → 表格。

可复跑：`qmemory bench`（默认读 bench/corpus.jsonl 与 bench/golden.jsonl）。
benchmark 的脚本 + 数据集随仓库开源，任何人都能重算这两个数。
"""
from __future__ import annotations

import json
from pathlib import Path

from . import graph, recall as recall_mod
from .store import Store

K_VALUES = (1, 3, 5)
DEFAULT_CORPUS = "bench/corpus.jsonl"
DEFAULT_GOLDEN = "bench/golden.jsonl"


def load_jsonl(path) -> list[dict]:
    p = Path(path)
    rows = []
    with p.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            rows.append(json.loads(line))
    return rows


def _corpus_today(corpus: list[dict]) -> str:
    """QM-16：基准日从语料最大 as_of 推导（不再写死 2026-12-30）；没有 as_of 就退回今天。"""
    dates = [str(r.get("as_of") or "")[:10] for r in corpus if r.get("as_of")]
    dates = [d for d in dates if len(d) == 10]
    return max(dates) if dates else __import__("datetime").date.today().isoformat()


def build_corpus_store(corpus: list[dict], *, today: str | None = None) -> Store:
    """把语料装进一个内存库（不碰用户数据）。"""
    st = Store(":memory:")
    for row in corpus:
        st.node_put(
            row["key"], row["claim"],
            kind=row.get("kind", "judgment"),
            title=row.get("title"), body=row.get("body", ""),
            trigger=row.get("trigger", ""), tags=row.get("tags", ""),
            entities=row.get("entities", ""), as_of=row.get("as_of"),
            falsified_by=row.get("falsified_by", ""),
            scope=row.get("scope", "bench"),
        )
    graph.refresh(st, today=today or _corpus_today(corpus))
    return st


def run(corpus_path=DEFAULT_CORPUS, golden_path=DEFAULT_GOLDEN,
        k_values=K_VALUES) -> dict:
    """算 recall@k 与 MRR。"""
    corpus = load_jsonl(corpus_path)
    golden = load_jsonl(golden_path)
    st = build_corpus_store(corpus)
    k_values = tuple(sorted(int(k) for k in k_values))
    kmax = max(k_values)
    hits = {k: 0 for k in k_values}
    rr = 0.0
    misses = []
    try:
        for g in golden:
            res = recall_mod.recall(st, g["query"], k=kmax, record_shown=False)
            got = [r["key"] for r in res]
            expect = list(g.get("expect") or [])
            rank = None
            for i, key in enumerate(got, 1):
                if key in expect:
                    rank = i
                    break
            for k in k_values:
                if any(key in expect for key in got[:k]):
                    hits[k] += 1
            if rank:
                rr += 1.0 / rank
            else:
                misses.append({
                    "id": g.get("id"), "query": g["query"], "expect": expect, "got": got,
                })
    finally:
        st.close()

    n = len(golden)
    out = {"n": n, "corpus": len(corpus), "k_values": list(k_values), "misses": misses}
    for k in k_values:
        out["recall@%d" % k] = round(hits[k] / n, 4) if n else None
    out["mrr"] = round(rr / n, 4) if n else None
    out["recall_at_k"] = out.get("recall@3")
    return out


def format_table(res: dict) -> str:
    lines = ["dsh-qMemory bench（n=%d 题 · corpus=%d 条）" % (res["n"], res["corpus"]), ""]
    lines.append("%-10s %s" % ("指标", "值"))
    for k in res["k_values"]:
        v = res.get("recall@%d" % k)
        lines.append("%-10s %s" % ("recall@%d" % k, "—" if v is None else "%.1f%%" % (v * 100)))
    lines.append("%-10s %s" % ("MRR", "—" if res.get("mrr") is None else "%.3f" % res["mrr"]))
    if res.get("misses"):
        lines.append("")
        lines.append("未命中 %d 题：" % len(res["misses"]))
        for m in res["misses"][:10]:
            lines.append("  - [%s] %s → 期望 %s，返回 %s" % (
                m.get("id"), m["query"], m["expect"], m["got"][:3]))
    return "\n".join(lines)


def write_markdown(res: dict, path, *, title: str = "dsh-qMemory benchmark") -> Path:
    """把结果写进 docs/BENCHMARK.md 之类的文件（README badge 的数据源）。"""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for k in res["k_values"]:
        v = res.get("recall@%d" % k)
        rows.append("| recall@%d | %s |" % (k, "—" if v is None else "%.1f%%" % (v * 100)))
    rows.append("| MRR | %s |" % ("—" if res.get("mrr") is None else "%.3f" % res["mrr"]))
    body = "\n".join([
        "# %s" % title,
        "",
        "> 由 `qmemory bench` 生成；可复跑，数据与脚本都在仓库内。",
        "",
        "- 题数：%d ｜ 语料：%d 条 ｜ 口径：`recall@k = expect key 出现在 top-k 的题数 / 总题数`" % (
            res["n"], res["corpus"]),
        "",
        "| 指标 | 值 |",
        "|---|---|",
        *rows,
        "",
        "复跑命令：",
        "",
        "```bash",
        "qmemory bench --corpus bench/corpus.jsonl --golden bench/golden.jsonl",
        "```",
        "",
    ])
    p.write_text(body, encoding="utf-8", newline="\n")
    return p
