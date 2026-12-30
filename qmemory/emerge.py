# -*- coding: utf-8 -*-
"""涌现：只落候选，人点头才成星（accept / dismiss）。

候选来源（§2.1「流星」）：
1. tension  —— 张力边（矛盾/并置）两端都活跃 → 需要人来解
2. question —— kind='question' 的待解节点，还没有语义边把它接进图
3. isolated —— 很亮（brightness ≥ min_brightness）却没有任何边
"""
from __future__ import annotations


def scan(store, today=None, *, min_brightness: float = 0.5) -> dict:
    """扫一遍库，把新候选落进 candidates 表（幂等）。"""
    nodes = {n["key"]: n for n in store.node_list(stage=("active", "settled"))}
    new = 0

    # 1) 张力边
    for e in store.edge_list(kind4="tension"):
        if e["a"] in nodes and e["b"] in nodes:
            _, created = store.cand_add(
                "tension",
                {"keys": [e["a"], e["b"]], "edge_id": e["id"],
                 "why": "张力边（%s）待解" % e["rel"]},
                score=float(e["weight"] or 0),
            )
            new += int(created)

    # 2) 待解问题（无任何语义/待解边）
    connected = set()
    for e in store.edge_list():
        if e["kind4"] in ("semantic", "pending"):
            connected.add(e["a"])
            connected.add(e["b"])
    for k, n in nodes.items():
        if n["kind"] == "question" and k not in connected:
            _, created = store.cand_add(
                "question",
                {"keys": [k], "why": "待解问题还没有边把它接进星图"},
                score=float(n.get("brightness") or 0),
            )
            new += int(created)

    # 3) 亮而孤立
    for k, n in nodes.items():
        if int(n.get("degree") or 0) == 0 and float(n.get("brightness") or 0) >= min_brightness:
            _, created = store.cand_add(
                "isolated",
                {"keys": [k], "why": "亮度 %.2f 却没有任何边" % float(n.get("brightness") or 0)},
                score=float(n.get("brightness") or 0),
            )
            new += int(created)

    return {"new": new, "open": len(store.cand_list(status="open"))}


def accept(store, cid: int) -> dict:
    return store.cand_resolve(cid, "accepted")


def dismiss(store, cid: int) -> dict:
    return store.cand_resolve(cid, "dismissed")


def conversion_rate(store):
    """涌现候选转化率 = accepted / (accepted + dismissed)；还没有处理过 → None。"""
    cands = store.cand_list()
    acc = sum(1 for c in cands if c["status"] == "accepted")
    dis = sum(1 for c in cands if c["status"] == "dismissed")
    if acc + dis == 0:
        return None
    return acc / (acc + dis)
