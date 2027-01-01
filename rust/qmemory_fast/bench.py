#!/usr/bin/env python
"""Compare pure-Python and Rust `text_scores` on a real qMemory database.

Usage:
    python rust/qmemory_fast/bench.py --db path/to/qmemory.db
"""

from __future__ import annotations

import argparse
import gc
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import qmemory_fast  # noqa: E402
from qmemory.core import recall  # noqa: E402
from qmemory.core.store import Store  # noqa: E402

QUERIES = [
    "PB 分位 估值",
    "毛利率 回升",
    "库存 周期",
    "现金流 质量",
    "银行 优先股 永续债",
    "ROE 支付率",
    "quantile data cache",
    "不存在的词xyz",
]


def _bench(fn, nodes, rounds: int) -> list[float]:
    samples = []
    for _ in range(rounds):
        gc.collect()
        start = time.perf_counter()
        for query in QUERIES:
            fn(nodes, query)
        samples.append((time.perf_counter() - start) / len(QUERIES))
    return samples


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", required=True, help="qMemory SQLite database")
    parser.add_argument("--rounds", type=int, default=8)
    args = parser.parse_args()

    st = Store(args.db, readonly=True)
    nodes = st.node_list()
    recall._FAST_TEXT = None
    recall._tokens_cached.cache_clear()

    start = time.perf_counter()
    recall.text_scores(nodes, QUERIES[0])
    py_cold = time.perf_counter() - start
    start = time.perf_counter()
    qmemory_fast.text_scores(nodes, QUERIES[0])
    rs_cold = time.perf_counter() - start

    for query in QUERIES:
        recall.text_scores(nodes, query)
        qmemory_fast.text_scores(nodes, query)

    py = _bench(recall.text_scores, nodes, args.rounds)
    rs = _bench(qmemory_fast.text_scores, nodes, args.rounds)
    py_med = statistics.median(py)
    rs_med = statistics.median(rs)

    print("nodes", len(nodes))
    print("first_py_s %.4f  first_rs_s %.4f" % (py_cold, rs_cold))
    print("warm_py_ms %.2f  warm_rs_ms %.2f  speedup %.2fx" % (
        py_med * 1000, rs_med * 1000, py_med / rs_med if rs_med else 0.0,
    ))
    print("py_samples_ms", [round(x * 1000, 2) for x in py])
    print("rs_samples_ms", [round(x * 1000, 2) for x in rs])
    st.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
