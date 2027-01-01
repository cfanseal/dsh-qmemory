# -*- coding: utf-8 -*-
"""星图（Star Map）：节点亮度、边权、星座。

星图 ≠ 普通图谱：节点会亮（亮度/星等）、会暗（衰减）、会迁移（星座）。
每个数字都可解释 —— explain_brightness() 能把公式拆成计算时用的行。

亮度公式（§5 ①）：
    brightness = 0.4·norm(hits_eff) + 0.3·recency + 0.2·confidence + 0.1·norm(degree)
      hits_eff   = hits × 0.95^(闲置周数)        久不用每周 ×0.95（用进废退）
      recency    = 0.5^(距 as_of 天数 / 30)        新鲜度：半衰期 30 天
      confidence = supported 1.0 / pending 0.5 / falsified 0.1
      norm(x)    = log1p(x)/log1p(max_x)（hits）/ x/max_x（degree）
      stage 因子  = active 1.0 / settled 0.9 / superseded 0.3 / retired 0.2

边权公式（§5 ②）：
    weight = rel_weight × min(strength/5, 1) × cross_validate_count
"""
from __future__ import annotations

import math
from datetime import date

from .util import clamp, to_date

# 四类边（§2.1）：语义 / 张力 / 待解 / 共现（机器，降权 0.2）
KIND4_WEIGHT = {"semantic": 1.0, "tension": 0.8, "pending": 0.5, "cooccur": 0.2}

REL_TO_KIND4 = {
    # 语义：同机制 / 同族 / 迁移 / 适用 / 支撑
    "supports": "semantic", "same_mechanism": "semantic", "same_family": "semantic",
    "migrates": "semantic", "applies": "semantic", "relates": "semantic",
    # 张力：矛盾 / 并置
    "contradicts": "tension", "juxtaposes": "tension", "tension": "tension",
    # 待解：问题
    "asks": "pending", "pending": "pending", "blocked_by": "pending",
    # 共现：机器（降权 0.2）
    "cooccurs": "cooccur", "cooccur": "cooccur",
}

REL_WEIGHT = {
    "supports": 1.0, "same_mechanism": 1.0, "same_family": 0.9, "migrates": 0.8,
    "applies": 0.8, "relates": 0.7,
    "contradicts": 0.8, "juxtaposes": 0.6,
    "asks": 0.5, "pending": 0.5, "blocked_by": 0.5,
    "cooccurs": 0.2, "cooccur": 0.2,
}

VERDICT_CONF = {"supported": 1.0, "pending": 0.5, "falsified": 0.1}
STAGE_FACTOR = {"active": 1.0, "settled": 0.9, "superseded": 0.3, "retired": 0.2}

BRIGHTNESS_WEIGHTS = {"hits": 0.4, "recency": 0.3, "confidence": 0.2, "degree": 0.1}
DECAY_PER_WEEK = 0.95
HALF_LIFE_DAYS = 30.0
DEFAULT_STRENGTH = 3.0

BRIGHTNESS_FORMULA = (
    "0.4*log1p(hits*0.95^idle_weeks)/log1p(max_hits) "
    "+ 0.3*0.5^(days_since_as_of/30) + 0.2*confidence(verdict) + 0.1*degree/max_degree; "
    "×stage_factor"
)
EDGE_WEIGHT_FORMULA = "rel_weight(rel) * min(strength/5, 1) * cross_validate_count"


def _d(v) -> date:
    return to_date(v) or date.today()


def infer_kind4(rel: str) -> str:
    """关系名 → 四类边。未知关系按语义边处理。"""
    r = (rel or "").strip().lower()
    if r in KIND4_WEIGHT:
        return r
    return REL_TO_KIND4.get(r, "semantic")


UNKNOWN_REL_WEIGHT = 0.7   # QM-04：未知 rel 回落 0.7（与 docs/METRICS.md 对齐，不再等同 supports）


def rel_weight(rel: str | None, kind4: str | None) -> float:
    r = (rel or "").strip().lower()
    if r in REL_WEIGHT:
        return REL_WEIGHT[r]
    return UNKNOWN_REL_WEIGHT


def edge_weight(*, kind4: str | None = None, rel: str | None = None,
                strength: float = DEFAULT_STRENGTH, cross_validate: int = 1) -> float:
    """weight = rel_weight × min(strength/5, 1) × cross_validate_count。"""
    rw = rel_weight(rel, kind4)
    s = clamp(float(strength) / 5.0, 0.0, 1.0)
    cv = max(float(cross_validate), 0.0)
    return round(rw * s * cv, 4)


def idle_weeks(node: dict, today) -> float:
    """距上次使用（无则创建时间）过了几周。"""
    t = _d(today)
    ref = to_date(node.get("last_used")) or to_date(node.get("created_at")) or t
    return max(0.0, (t - ref).days / 7.0)


def effective_hits(node: dict, today) -> float:
    """hits × 0.95^(闲置周数) —— 久不用会衰减。"""
    return float(node.get("hits") or 0) * (DECAY_PER_WEEK ** idle_weeks(node, today))


def recency(node: dict, today) -> float:
    """新鲜度 0.5^(距 as_of 天数 / 30)；无 as_of 时退回 last_used / created_at。"""
    t = _d(today)
    ref = (to_date(node.get("as_of")) or to_date(node.get("last_used"))
           or to_date(node.get("created_at")) or t)
    days = max(0, (t - ref).days)
    return 0.5 ** (days / HALF_LIFE_DAYS)


def confidence(node: dict) -> float:
    return float(VERDICT_CONF.get(str(node.get("verdict") or "pending"), 0.5))


def explain_brightness(node: dict, *, max_hits: float, max_degree: float, today=None) -> dict:
    """把亮度拆成可逐项核对的分量 + 公式。"""
    t = _d(today)
    eff = effective_hits(node, t)
    max_hits = max(float(max_hits or 0.0), 1e-9)
    h = math.log1p(eff) / math.log1p(max_hits) if max_hits > 1e-9 else 0.0
    h = clamp(h)
    rec = recency(node, t)
    conf = confidence(node)
    deg = min(float(node.get("degree") or 0) / max_degree, 1.0) if max_degree else 0.0
    raw = (BRIGHTNESS_WEIGHTS["hits"] * h + BRIGHTNESS_WEIGHTS["recency"] * rec
           + BRIGHTNESS_WEIGHTS["confidence"] * conf + BRIGHTNESS_WEIGHTS["degree"] * deg)
    sf = STAGE_FACTOR.get(str(node.get("stage") or "active"), 1.0)
    return {
        "hits": node.get("hits", 0), "idle_weeks": round(idle_weeks(node, t), 3),
        "hits_eff": round(eff, 4), "norm_hits": round(h, 4),
        "days_since_as_of": (t - (to_date(node.get("as_of")) or t)).days,
        "recency": round(rec, 4), "confidence": conf,
        "degree": node.get("degree", 0), "max_degree": max_degree, "norm_degree": round(deg, 4),
        "stage_factor": sf, "raw": round(raw, 4),
        "brightness": round(clamp(raw * sf), 4),
        "formula": BRIGHTNESS_FORMULA,
    }


def star_grade(brightness: float) -> int:
    """亮度 → 星等 1..5 星（5 最亮）。"""
    b = clamp(float(brightness))
    return 1 + min(4, int(b * 5))


def refresh(store, today=None) -> dict:
    """重算全部边权 + 节点亮度/星等/度，并写回库。时间流逝本身就会让亮度下降。"""
    t = _d(today)
    nodes = store.node_list()
    edges = store.edge_list()

    # 1) 边权
    for e in edges:
        w = edge_weight(kind4=e["kind4"], rel=e["rel"], strength=e["strength"],
                        cross_validate=e["cross_validate"])
        store.conn.execute("UPDATE edges SET weight=? WHERE id=?", (w, e["id"]))
        e["weight"] = w

    # 2) 度（只数 weight>0 的边、两端都存在的节点）
    keys = {n["key"] for n in nodes}
    deg = {k: 0 for k in keys}
    for e in edges:
        if e["weight"] > 0:
            if e["a"] in deg:
                deg[e["a"]] += 1
            if e["b"] in deg:
                deg[e["b"]] += 1

    max_hits = max([effective_hits(n, t) for n in nodes] + [0.0])
    max_deg = max(list(deg.values()) + [0])

    out = {}
    for n in nodes:
        n2 = dict(n)
        n2["degree"] = deg.get(n["key"], 0)
        det = explain_brightness(n2, max_hits=max_hits, max_degree=max_deg, today=t)
        b = det["brightness"]
        s = star_grade(b)
        store.conn.execute(
            "UPDATE nodes SET degree=?, brightness=?, stars=? WHERE key=?",
            (n2["degree"], b, s, n["key"]),
        )
        out[n["key"]] = b
    store.conn.commit()
    return {
        "nodes": len(nodes), "edges": len(edges),
        "max_hits": round(max_hits, 4), "max_degree": max_deg,
        "max_brightness": max(out.values()) if out else 0.0,
    }


def constellations(store, min_size: int = 3) -> list[list[str]]:
    """星座 = 连通分量（≥min_size 个 active/settled 节点）。

    共现边（机器弱关系）不参与连通，避免噪声把全图连成一片。
    """
    nodes = [n for n in store.node_list(stage=("active", "settled"))]
    keys = {n["key"] for n in nodes}
    parent = {k: k for k in keys}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    for e in store.edge_list():
        if e["kind4"] == "cooccur" or (e["weight"] or 0) <= 0:
            continue
        if e["a"] in keys and e["b"] in keys:
            union(e["a"], e["b"])

    groups: dict[str, list[str]] = {}
    for k in keys:
        groups.setdefault(find(k), []).append(k)
    out = [sorted(v) for v in groups.values() if len(v) >= min_size]
    out.sort(key=lambda g: (-len(g), g[0]))
    return out


def star_map(store, today=None, max_nodes: int | None = None) -> dict:
    """一份完整的星图快照（给 UI / 导出用）。

    max_nodes：大库可视化时按亮度取前 N 个节点并裁边，避免浏览器 O(n²) 卡死。
    """
    nodes = store.node_list()
    total_nodes = len(nodes)
    if max_nodes and total_nodes > int(max_nodes):
        nodes = sorted(
            nodes,
            key=lambda n: (
                -(n.get("brightness") or 0),
                0 if n.get("stage") in ("active", "settled") else 1,
                n["key"],
            ),
        )[:int(max_nodes)]
    edges = store.edge_list()
    if max_nodes and total_nodes > int(max_nodes):
        live = {n["key"] for n in nodes}
        edges = [e for e in edges if e["a"] in live and e["b"] in live]
    return {
        "generated_at": (to_date(today) or date.today()).isoformat(),
        "total_nodes": total_nodes,
        "nodes": [
            {k: n.get(k) for k in (
                "key", "title", "claim", "kind", "scope", "stage", "as_of", "verdict",
                "falsified_by", "hits", "shown", "rejected", "brightness", "stars",
                "degree", "tags", "trigger", "revise_count", "supersedes", "superseded_by")}
            for n in nodes
        ],
        "edges": [
            {k: e.get(k) for k in (
                "id", "a", "b", "rel", "kind4", "strength", "weight",
                "cross_validate", "evidence")}
            for e in edges
        ],
        "constellations": constellations(store),
        "stats": store.counts(),
    }
