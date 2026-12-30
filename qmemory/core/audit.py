# -*- coding: utf-8 -*-
"""审计台：把「实核 / 复现 / 记账」做成可重复运行的规则。

每条发现 = finding（fid / level / rule / detail / status）。
常见三类坑（R01–R12 里抓过的）：
  1. 「看起来是数字，其实是常量」→ strength-flat / brightness-flat
  2. 「两套口径」→ missing-formula（每个指标必须写公式）
  3. 「淘汰名还在」→ dangling-supersede
"""
from __future__ import annotations

from datetime import date

from . import score, verify
from .util import to_date

RULES = (
    ("strength-flat", "warn", "≥3 条边且 strength 全部相同 → 评分字段没有区分度"),
    ("brightness-flat", "warn", "≥3 个节点且 brightness 全部相同 → 亮度没有区分度"),
    ("orphan-edge", "error", "边的端点不在 nodes 表"),
    ("dangling-supersede", "error", "superseded_by / supersedes 指向不存在的 key"),
    ("dangling-assert", "warn", "断言关联的 key 不存在"),
    ("stale-asof", "warn", "as_of 过期且 verdict 未判（过期未复员）"),
    ("missing-formula", "error", "指标缺口径公式（防两套口径）"),
    ("missing-falsified", "warn", "活跃 judgment 缺 falsified_by（且不是逃生阀写入）"),
    ("never-used", "info", "从未被采用过的 judgment（提示，不是错误）"),
)


def _rules(store, today=None, ttl_days: int = 90) -> list[tuple[str, str, str]]:
    """跑所有规则，返回 [(rule, level, detail)]。"""
    t = to_date(today) or date.today()
    out: list[tuple[str, str, str]] = []

    nodes = store.node_list()
    keys = {n["key"] for n in nodes}
    edges = store.edge_list()

    # 1) strength 常量
    if len(edges) >= 3:
        vals = {round(float(e.get("strength") or 0), 4) for e in edges}
        if len(vals) == 1:
            out.append(("strength-flat", "warn",
                        "%d 条边的 strength 全为 %s，没有区分度" % (len(edges), next(iter(vals)))))

    # 2) brightness 常量
    if len(nodes) >= 3:
        vals = {round(float(n.get("brightness") or 0), 4) for n in nodes}
        if len(vals) == 1:
            out.append(("brightness-flat", "warn",
                        "%d 个节点的 brightness 全为 %s（可能还没 refresh）" % (len(nodes), next(iter(vals)))))

    # 3) 孤儿边
    for e in edges:
        if e["a"] not in keys or e["b"] not in keys:
            out.append(("orphan-edge", "error",
                        "边 #%s %s→%s 端点不存在" % (e["id"], e["a"], e["b"])))

    # 4) 悬空的 supersede 指针
    for n in nodes:
        if n.get("supersedes") and n["supersedes"] not in keys:
            out.append(("dangling-supersede", "error",
                        "%s 的 supersedes 指向不存在的 %s" % (n["key"], n["supersedes"])))
        if n.get("superseded_by") and n["superseded_by"] not in keys:
            out.append(("dangling-supersede", "error",
                        "%s 的 superseded_by 指向不存在的 %s" % (n["key"], n["superseded_by"])))

    # 5) 悬空断言
    for a in store.assert_list(status="pending"):
        if a.get("key") and a["key"] not in keys:
            out.append(("dangling-assert", "warn",
                        "断言 #%s 关联的 key 不存在：%s" % (a["id"], a["key"])))

    # 6) 过期未复员
    stale = verify.stale_nodes(store, t, ttl_days)
    if stale:
        out.append(("stale-asof", "warn",
                    "%d 个节点 as_of 超过 %d 天仍未复员：%s" % (
                        len(stale), int(ttl_days), ",".join(x["key"] for x in stale[:5]))))

    # 7) 指标口径公式
    for name, meta in score.METRICS.items():
        if not str(meta.get("formula") or "").strip():
            out.append(("missing-formula", "error", "指标 %s 缺口径公式" % name))

    # 8) 缺 falsified_by 的活跃 judgment（逃生阀写入的不算）
    for n in nodes:
        if n["kind"] == "judgment" and n["stage"] in ("active", "settled"):
            if not (n.get("falsified_by") or "").strip() and not n.get("escape_flag"):
                out.append(("missing-falsified", "warn",
                            "%s 缺 falsified_by（stage=%s）" % (n["key"], n["stage"])))

    # 9) 从未被采用
    never = [n["key"] for n in nodes
             if n["kind"] == "judgment" and n["stage"] == "active" and (n.get("hits") or 0) == 0]
    if never:
        out.append(("never-used", "info",
                    "%d 个 judgment 从未被采用：%s" % (len(never), ",".join(never[:5]))))

    return out


def run(store, today=None, ttl_days: int = 90) -> dict:
    """跑审计：写 findings（幂等），上次 open 这次没复现的标 fixed。"""
    hits = _rules(store, today=today, ttl_days=ttl_days)
    live = set()
    for rule, level, detail in hits:
        live.add(store.finding_upsert(rule, detail, level))
    for f in store.finding_list(status="open"):
        if f["fid"] not in live:
            store.finding_set_status(f["fid"], "fixed")
    by_level = {"error": 0, "warn": 0, "info": 0}
    for _, level, _ in hits:
        by_level[level] = by_level.get(level, 0) + 1
    return {"total": len(hits), "by_level": by_level, "findings": hits}


def summary(store) -> dict:
    """当前 open 的审计发现（按级别计数）。"""
    open_f = store.finding_list(status="open")
    return {
        "open": len(open_f),
        "by_level": {lv: sum(1 for f in open_f if f["level"] == lv)
                     for lv in ("error", "warn", "info")},
        "waived": len(store.finding_list(status="waived")),
    }
