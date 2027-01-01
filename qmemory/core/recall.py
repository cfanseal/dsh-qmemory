# -*- coding: utf-8 -*-
"""检索：多信号 —— 词面（BM25 风格 · 字段加权）+ 边遍历 + 亮度 + 可选 embedding。

- 字段权重（继承 Brain3.8X）：trigger 1.8 > title 1.5 > claim 1.0 > body 0.6
- 边遍历：从词面命中的种子沿边扩散 1 跳，得分 × 边权 × alpha
- 亮度：graph.refresh 算好的 brightness
- embedding 只做「补充召回」，不是主路径；不传 embedder 就完全不启用
- 可选：设置 QMEMORY_FAST=1 时，text_scores 交给 rust/qmemory_fast 的 PyO3 扩展；
  扩展缺失或未设置变量时回退纯 Python。默认仍只依赖标准库。

融合：
    无 embedding：0.60·norm(text) + 0.25·norm(edge) + 0.15·brightness
    有 embedding：0.50·norm(text) + 0.20·norm(edge) + 0.15·brightness + 0.15·cosine

展示 ≠ 采用：recall 只给节点 shown+1，不涨 hits（涨 hits 走 feedback.use）。
"""
from __future__ import annotations

import math
import os
from collections import Counter
from functools import lru_cache

from .util import tokenize

FIELD_WEIGHTS = {"trigger": 1.8, "title": 1.5, "claim": 1.0, "body": 0.6}

_FAST_TEXT = None
if os.environ.get("QMEMORY_FAST", "").strip().lower() in {"1", "true", "yes", "on"}:
    try:
        from qmemory_fast import text_scores as _FAST_TEXT  # type: ignore[no-redef]
    except ImportError:
        _FAST_TEXT = None


@lru_cache(maxsize=20000)
def _tokens_cached(text: str) -> tuple[str, ...]:
    """同进程内缓存字段分词；真实大库/管理台重复查询时省掉主要 CPU。"""
    return tuple(tokenize(text))


def _norm(d: dict) -> dict:
    m = max(d.values()) if d else 0
    if not m or m <= 0:
        return {}
    return {k: v / m for k, v in d.items()}


def _cosine(a, b) -> float:
    if not a or not b:
        return 0.0
    if len(a) != len(b):                       # QM-15：维度不一致要报错，不能静默截断给满分
        raise ValueError("embedding 维度不一致：%d vs %d" % (len(a), len(b)))
    n = len(a)
    dot = sum(a[i] * b[i] for i in range(n))
    na = math.sqrt(sum(x * x for x in a[:n]))
    nb = math.sqrt(sum(x * x for x in b[:n]))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def text_scores(nodes: list[dict], query: str) -> dict[str, float]:
    """BM25 风格词面分。

    对每个 query 词：取**最强字段**的权重（trigger 1.8 > title 1.5 > claim 1.0 > body 0.6）
    × tf 饱和（1+ln tf） × idf；再乘 query 词覆盖度。
    取最强字段而不是各字段相加 —— 否则默认 title=claim 时同一句话会被算两遍，
    「trigger 权重最高」的语义就失效了。
    """
    if _FAST_TEXT is not None:
        return _FAST_TEXT(nodes, query)
    terms = set(tokenize(query))
    if not terms or not nodes:
        return {}
    n_docs = len(nodes)
    prepared = []
    df: Counter = Counter()
    for n in nodes:
        ft = {f: Counter(_tokens_cached(n.get(f) or "")) for f in FIELD_WEIGHTS}
        alltoks: set[str] = set()
        for toks in ft.values():
            alltoks.update(toks)
        hit_terms = terms & alltoks
        for t in hit_terms:
            df[t] += 1
        prepared.append((n["key"], ft, alltoks, hit_terms))

    out: dict[str, float] = {}
    for key, ft, alltoks, hit_terms in prepared:
        if not hit_terms:
            continue
        s = 0.0
        for t in hit_terms:
            idf = math.log(1.0 + (n_docs - df[t] + 0.5) / (df[t] + 0.5))
            best = 0.0
            for f, w in FIELD_WEIGHTS.items():
                tf = ft[f][t]
                if tf:
                    best = max(best, w * (1.0 + math.log(tf)))
            s += idf * best
        s *= 0.5 + 0.5 * (len(hit_terms) / len(terms))
        if s > 0:
            out[key] = round(s, 6)
    return out


def expand(seed: dict[str, float], edges: list[dict], *, alpha: float = 0.5,
           hops: int = 1) -> dict[str, float]:
    """沿边扩散：新节点得分 = max(种子分 × 边权 × alpha)，多跳递推。"""
    if not seed or hops <= 0:
        return {}
    cur = dict(seed)
    out: dict[str, float] = {}
    for _ in range(int(hops)):
        nxt: dict[str, float] = {}
        for e in edges:
            w = float(e.get("weight") or 0.0)
            if w <= 0:
                continue
            a, b = e.get("a"), e.get("b")
            if not a or not b:
                continue
            if a in cur:
                nxt[b] = max(nxt.get(b, 0.0), cur[a] * w * alpha)
            if b in cur:
                nxt[a] = max(nxt.get(a, 0.0), cur[b] * w * alpha)
        for k, v in nxt.items():
            if k in seed:          # QM-03：扩散分量不含词面种子（否则无边节点也会 edge=1.0）
                continue
            if v > out.get(k, 0.0):
                out[k] = v
        cur = nxt
        if not cur:
            break
    return out


def recall(store, query: str, k: int = 6, *, hops: int = 1, alpha: float = 0.5,
           include_inactive: bool = False, record_shown: bool = True,
           embedder=None, scope=None, min_text: float = 0.0) -> list[dict]:
    """检索 top-k 知识。返回 [{key,title,claim,kind,stage,score,parts,via,...}]。

    - scope：可选；限定某（些）scope 的节点（str 或 tuple/list）
    - 相关度下限（QM-02）：词面 / 边 / cosine 全为 0 的节点（纯亮度填充）不再入选
    """
    q = (query or "").strip()
    if not q:
        return []
    stage = None if include_inactive else ("active", "settled")
    nodes = store.node_list(stage=stage, scope=scope)
    if not nodes:
        return []
    live = {n["key"] for n in nodes}
    try:
        from . import review as review_mod
        pending_asserts: dict[str, str] = {}
        for a in store.assert_list(status="pending"):
            if a.get("key"):
                due = review_mod.effective_due(store, a)
                if due and (a["key"] not in pending_asserts or due < pending_asserts[a["key"]]):
                    pending_asserts[a["key"]] = due
    except Exception:  # noqa: BLE001
        pending_asserts = {}

    ts = text_scores(nodes, q)
    tn = _norm(ts)

    edges = [e for e in store.edge_list()
             if (e["weight"] or 0) > 0 and e["a"] in live and e["b"] in live]
    if hops > 0 and tn:
        es = expand(tn, edges, alpha=alpha, hops=hops)
    else:
        es = dict(tn)
    en = _norm(es)

    cos: dict[str, float] = {}
    if embedder is not None:
        qv = embedder(q)
        for n in nodes:
            text = "%s %s" % (n.get("title") or "", n.get("claim") or "")
            cos[n["key"]] = max(0.0, _cosine(qv, embedder(text)))

    rows = []
    for n in nodes:
        key = n["key"]
        t = tn.get(key, 0.0)
        e = en.get(key, 0.0)
        b = float(n.get("brightness") or 0.0)
        c = cos.get(key, 0.0)
        if embedder is not None:
            score = 0.50 * t + 0.20 * e + 0.15 * b + 0.15 * c
        else:
            score = 0.60 * t + 0.25 * e + 0.15 * b
        # QM-02：词面、边、cosine 全为 0 → 只是「亮度填充」，不要
        if t <= min_text and e <= 0 and c <= 0:
            continue
        if embedder is not None and c > 0 and t <= 0 and e <= 0:
            via = "embedding"
        elif t > 0:
            via = "text"
        elif e > 0:
            via = "edge"
        else:
            via = "brightness"
        rows.append({
            "key": key, "title": n.get("title"), "claim": n.get("claim"),
            "kind": n.get("kind"), "stage": n.get("stage"), "scope": n.get("scope"),
            "as_of": n.get("as_of"), "verdict": n.get("verdict"),
            "falsified_by": n.get("falsified_by"), "confidence": n.get("confidence"),
            "due": pending_asserts.get(key),
            "stars": n.get("stars"), "brightness": b,
            "score": round(score, 4),
            "parts": {"text": round(t, 4), "edge": round(e, 4),
                      "brightness": round(b, 4), "cosine": round(c, 4)},
            "via": via,
        })
    rows.sort(key=lambda r: (-r["score"], r["key"]))
    rows = rows[: max(int(k), 0)]
    if record_shown and rows:
        from . import feedback
        feedback.mark_shown(store, [r["key"] for r in rows])
    return rows
