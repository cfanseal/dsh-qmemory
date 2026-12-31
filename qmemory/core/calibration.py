# -*- coding: utf-8 -*-
"""置信度校准（0.7）：把 review 的 confidence_after 与最终 verdict 对照。

口径：
- 只取当前 verdict ∈ {supported, falsified} 的节点；
- 每个节点取“最近一条带 confidence_after 的 supported/falsified review”；
- outcome = supported 1 / falsified 0；
- Brier = mean((confidence - outcome)^2)，越低越好，无样本返回 None；
- ECE = 按 0.2 分桶的加权 |平均置信度 - 实际支持率|，无样本返回 None。
"""
from __future__ import annotations

from .util import now_iso

BINS = 5


def _items(store):
    out = []
    for n in store.node_list():
        verdict = n.get("verdict")
        if verdict not in ("supported", "falsified"):
            continue
        row = store.conn.execute(
            "SELECT * FROM reviews WHERE key=? AND decision IN ('supported','falsified')"
            " AND confidence_after IS NOT NULL ORDER BY id DESC LIMIT 1",
            (n["key"],),
        ).fetchone()
        if row is None:
            continue
        try:
            conf = float(row["confidence_after"])
        except (TypeError, ValueError):
            continue
        conf = min(1.0, max(0.0, conf))
        out.append({
            "key": n["key"],
            "confidence": conf,
            "outcome": 1 if verdict == "supported" else 0,
            "verdict": verdict,
            "review_id": int(row["id"]),
            "review_at": row["created_at"],
            "confidence_after": row["confidence_after"],
        })
    return out


def report(store) -> dict:
    items = _items(store)
    n = len(items)
    bins = []
    for i in range(BINS):
        lo, hi = i / BINS, (i + 1) / BINS
        members = [x for x in items
                   if (x["confidence"] >= lo and
                       (x["confidence"] < hi or (i == BINS - 1 and x["confidence"] <= hi)))]
        if members:
            avg_conf = sum(x["confidence"] for x in members) / len(members)
            avg_out = sum(x["outcome"] for x in members) / len(members)
            bins.append({
                "lo": round(lo, 2), "hi": round(hi, 2), "n": len(members),
                "avg_confidence": round(avg_conf, 6),
                "outcome_rate": round(avg_out, 6),
                "gap": round(abs(avg_conf - avg_out), 6),
            })
        else:
            bins.append({"lo": round(lo, 2), "hi": round(hi, 2), "n": 0,
                         "avg_confidence": None, "outcome_rate": None, "gap": None})
    if n:
        brier = sum((x["confidence"] - x["outcome"]) ** 2 for x in items) / n
        ece = sum((b["n"] / n) * b["gap"] for b in bins if b["n"]) if n else None
        avg_conf = sum(x["confidence"] for x in items) / n
        base_rate = sum(x["outcome"] for x in items) / n
    else:
        brier = None
        ece = None
        avg_conf = None
        base_rate = None
    return {
        "generated_at": now_iso(),
        "n": n,
        "brier": None if brier is None else round(brier, 6),
        "ece": None if ece is None else round(ece, 6),
        "avg_confidence": None if avg_conf is None else round(avg_conf, 6),
        "outcome_rate": None if base_rate is None else round(base_rate, 6),
        "bins": bins,
        "items": items,
        "formula": "Brier=mean((confidence_after-outcome)^2); ECE=Σ(n_bin/n)·|avg_conf_bin-outcome_rate_bin|",
    }


def brier(store) -> float | None:
    return report(store)["brier"]
