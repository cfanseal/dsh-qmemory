# -*- coding: utf-8 -*-
"""反馈回路：展示（shown）≠ 采用（use）；采用后可判对错。

- mark_shown：检索展示时只加 shown，不涨 hits
- use：真被用于判断才记 accepted（hits+1，用一次 → 亮度里的 hits 上升）；
       rejected = 检索到但不适合当下（不计 hits，只加 rejected）
- judge：给某次 accepted 判对错（right=True/False）
"""
from __future__ import annotations

from .util import now_iso


def mark_shown(store, keys, purpose: str = "") -> int:
    """批量给节点 shown+1。返回更新条数。"""
    if isinstance(keys, str):
        keys = [keys]
    now = now_iso()
    n = 0
    with store.conn:
        for k in keys:
            cur = store.conn.execute(
                "UPDATE nodes SET shown=shown+1, updated_at=? WHERE key=?", (now, k))
            n += cur.rowcount
    return n


def use(store, key: str, outcome: str = "accepted", *, right=None,
        purpose: str = "") -> dict:
    """采用一条知识。outcome: accepted / rejected。"""
    return store.use_record(key, outcome, right=right, purpose=purpose)


def judge(store, use_id: int, right) -> dict | None:
    """给某次采用判对错。"""
    return store.use_judge(use_id, right)


def adoption_stats(store) -> dict:
    """采用率 / 采用准确率 / 判对准确率（口径见 docs/METRICS.md）。"""
    judgments = store.node_list(kind="judgment")
    n_j = len(judgments)
    used = sum(1 for n in judgments if (n.get("hits") or 0) > 0)
    uses = store.use_list(limit=1000000)
    acc = sum(1 for u in uses if u["outcome"] == "accepted")
    rej = sum(1 for u in uses if u["outcome"] == "rejected")
    judged = [u for u in uses if u["outcome"] == "accepted" and u["right"] is not None]
    right = sum(1 for u in judged if u["right"] == 1)
    return {
        "judgments": n_j,
        "adopted_nodes": used,
        "adoption_rate": (used / n_j) if n_j else None,
        "accepted_uses": acc,
        "rejected_uses": rej,
        "use_precision": (acc / (acc + rej)) if (acc + rej) else None,
        "judged_accepted": len(judged),
        "right": right,
        "adoption_accuracy": (right / len(judged)) if judged else None,
    }
