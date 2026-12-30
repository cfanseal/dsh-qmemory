# -*- coding: utf-8 -*-
"""把一份 seed.jsonl（模板 / 语料）加载进 qMemory 数据库。

用法：
    python examples/load_seed.py templates/investing/seed.jsonl --db .qmemory/qmemory.db
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from qmemory.core import graph, revise  # noqa: E402
from qmemory.core.store import Store  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="加载 seed.jsonl 到 qMemory")
    ap.add_argument("seed")
    ap.add_argument("--db", default=".qmemory/qmemory.db")
    a = ap.parse_args()

    rows = []
    with open(a.seed, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line and not line.startswith("#"):
                rows.append(json.loads(line))

    st = Store(a.db)
    n = 0
    for r in rows:
        revise.remember(
            st, r["claim"], key=r["key"], kind=r.get("kind", "judgment"),
            title=r.get("title"), body=r.get("body", ""), trigger=r.get("trigger", ""),
            tags=r.get("tags", ""), entities=r.get("entities", ""),
            as_of=r.get("as_of"), falsified_by=r.get("falsified_by"),
            scope=r.get("scope", "default"), allow_missing=True,
        )
        n += 1
    graph.refresh(st)
    print("✅ 已加载 %d 条 → %s（节点 %d）" % (n, st.path, st.counts()["nodes"]))
    st.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
