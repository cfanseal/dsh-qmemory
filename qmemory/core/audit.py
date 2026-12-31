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

from . import impact, score, verify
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
    ("scope-mismatch", "warn", "库的 scope_kind 与节点 scope 不一致（写错库）"),
    ("cross-scope-dupe", "warn", "同一个 key 同时出现在多个域"),
    ("job-orphan", "warn", "runs.jsonl 里的 job 在 jobs.jsonl 里没有定义（QM-62 第 12 条）"),
    ("legacy-edge-direction", "warn",
     "存量 supports/applies/migrates/contradicts 边方向为 legacy，不参与影响传播（link 重链即转 forward）"),
)


def _rules(store, today=None, ttl_days: int = 90) -> list[tuple[str, str, str]]:
    """跑所有规则，返回 [(rule, level, detail)]（保持三元组，向后兼容）。"""
    return [(r, lv, d) for r, lv, d, _sub in _rules_with_subject(store, today=today, ttl_days=ttl_days)]


def _rules_with_subject(store, today=None, ttl_days: int = 90) -> list[tuple[str, str, str, str]]:
    """跑所有规则，返回 [(rule, level, detail, subject)]；subject 是稳定主体键（QM-18）。"""
    t = to_date(today) or date.today()
    out: list[tuple[str, str, str, str]] = []

    nodes = store.node_list()
    keys = {n["key"] for n in nodes}
    edges = store.edge_list()

    # 1) strength 常量
    if len(edges) >= 3:
        vals = {round(float(e.get("strength") or 0), 4) for e in edges}
        if len(vals) == 1:
            out.append(("strength-flat", "warn",
                        "%d 条边的 strength 全为 %s，没有区分度" % (len(edges), next(iter(vals))),
                        "strength-flat"))

    # 2) brightness 常量
    if len(nodes) >= 3:
        vals = {round(float(n.get("brightness") or 0), 4) for n in nodes}
        if len(vals) == 1:
            out.append(("brightness-flat", "warn",
                        "%d 个节点的 brightness 全为 %s（可能还没 refresh）" % (len(nodes), next(iter(vals))),
                        "brightness-flat"))

    # 3) 孤儿边
    for e in edges:
        if e["a"] not in keys or e["b"] not in keys:
            out.append(("orphan-edge", "error",
                        "边 #%s %s→%s 端点不存在" % (e["id"], e["a"], e["b"]),
                        "edge:%s" % e["id"]))

    # 3b) 存量边方向未确认：legacy 不自动传播（0.6 判断台账）
    for e in impact.legacy_edges(store):
        out.append(("legacy-edge-direction", "warn",
                    "边 #%s %s -[%s]-> %s 方向=legacy，不参与自动影响传播；"
                    "重跑 qmemory link 确认方向后转为 forward" % (
                        e["id"], e["a"], e["rel"], e["b"]),
                    "edge:%s" % e["id"]))

    # 4) 悬空的 supersede 指针
    for n in nodes:
        if n.get("supersedes") and n["supersedes"] not in keys:
            out.append(("dangling-supersede", "error",
                        "%s 的 supersedes 指向不存在的 %s" % (n["key"], n["supersedes"]),
                        "%s:supersedes" % n["key"]))
        if n.get("superseded_by") and n["superseded_by"] not in keys:
            out.append(("dangling-supersede", "error",
                        "%s 的 superseded_by 指向不存在的 %s" % (n["key"], n["superseded_by"]),
                        "%s:superseded_by" % n["key"]))

    # 5) 悬空断言
    for a in store.assert_list(status="pending"):
        if a.get("key") and a["key"] not in keys:
            out.append(("dangling-assert", "warn",
                        "断言 #%s 关联的 key 不存在：%s" % (a["id"], a["key"]),
                        "assert:%s" % a["id"]))

    # 6) 过期未复员
    stale = verify.stale_nodes(store, t, ttl_days)
    if stale:
        out.append(("stale-asof", "warn",
                    "%d 个节点 as_of 超过 %d 天仍未复员：%s" % (
                        len(stale), int(ttl_days), ",".join(x["key"] for x in stale[:5])),
                    "stale-asof"))

    # 7) 指标口径公式
    for name, meta in score.METRICS.items():
        if not str(meta.get("formula") or "").strip():
            out.append(("missing-formula", "error", "指标 %s 缺口径公式" % name, name))

    # 8) 缺 falsified_by 的活跃 judgment（逃生阀写入的不算）
    for n in nodes:
        if n["kind"] == "judgment" and n["stage"] in ("active", "settled"):
            if not (n.get("falsified_by") or "").strip() and not n.get("escape_flag"):
                out.append(("missing-falsified", "warn",
                            "%s 缺 falsified_by（stage=%s）" % (n["key"], n["stage"]),
                            n["key"]))

    # 9) 从未被采用
    never = [n["key"] for n in nodes
             if n["kind"] == "judgment" and n["stage"] == "active" and (n.get("hits") or 0) == 0]
    if never:
        out.append(("never-used", "info",
                    "%d 个 judgment 从未被采用：%s" % (len(never), ",".join(never[:5])),
                    "never-used"))

    # 10) scope-mismatch：库标了 scope_kind（project/shared/profile/harness:<id>）时，
    #     库里出现别的 scope 的节点 → 说明写错库了（0.3 多域，跨域检查用）
    sk = store.meta_get("scope_kind")
    if sk:
        allowed = {sk, "default"} if sk == "project" else {sk}
        for n in nodes:
            if (n.get("scope") or "default") not in allowed:
                out.append(("scope-mismatch", "warn",
                            "%s 的 scope=%s 与库的 scope_kind=%s 不一致" % (
                                n["key"], n.get("scope"), sk),
                            "scope:%s" % n["key"]))

    # 11) job-orphan（QM-62 的第 12 条）：runs.jsonl 里出现 jobs.jsonl 没定义的 job
    try:
        from . import jobs as jobs_mod
        runs = jobs_mod.runs(store.path, n=100000)
        job_ids = {j.get("id") for j in jobs_mod.list_jobs(store.path)}
        orphans = sorted({str(r.get("job")) for r in runs
                          if r.get("job") and r["job"] not in job_ids})
        for jid in orphans:
            out.append(("job-orphan", "warn",
                        "runs 里的 job %s 没有对应的 jobs.jsonl 定义" % jid,
                        "job:%s" % jid))
    except Exception:  # noqa: BLE001
        pass

    return out


def run(store, today=None, ttl_days: int = 90, extra_stores=None) -> dict:
    """跑审计：写 findings（幂等），上次 open 这次没复现的标 fixed。

    extra_stores：可选 [(kind, Store)]，给了就顺带跑一次 cross-scope-dupe（跨域同名 key）。
    """
    rows = _rules_with_subject(store, today=today, ttl_days=ttl_days)
    if extra_stores:
        mine = {n["key"] for n in store.node_list()}
        for kind, other in extra_stores:
            try:
                theirs = {n["key"] for n in other.node_list()}
            except Exception:  # noqa: BLE001
                continue
            for key in sorted(mine & theirs):
                rows.append(("cross-scope-dupe", "warn",
                             "key %s 同时出现在本库与 %s 域" % (key, kind),
                             "%s:%s" % (kind, key)))
    live = set()
    for rule, level, detail, subj in rows:
        live.add(store.finding_upsert(rule, detail, level, subject=subj))
    for f in store.finding_list(status="open"):
        if f["fid"] not in live:
            store.finding_set_status(f["fid"], "fixed")
    by_level = {"error": 0, "warn": 0, "info": 0}
    for _r, level, _d, _s in rows:
        by_level[level] = by_level.get(level, 0) + 1
    hits = [(r, lv, d) for r, lv, d, _s in rows]
    return {"total": len(hits), "by_level": by_level, "findings": hits}


def scan(store, today=None, ttl_days: int = 90) -> dict:
    """只读扫描：同 run 的规则结果，但不写 findings 台账（MCP/只读工具用）。"""
    rows = _rules_with_subject(store, today=today, ttl_days=ttl_days)
    by_level = {"error": 0, "warn": 0, "info": 0}
    for _r, level, _d, _s in rows:
        by_level[level] = by_level.get(level, 0) + 1
    return {
        "total": len(rows),
        "by_level": by_level,
        "findings": [(r, lv, d) for r, lv, d, _s in rows],
    }


def summary(store) -> dict:
    """当前 open 的审计发现（按级别计数）。"""
    open_f = store.finding_list(status="open")
    return {
        "open": len(open_f),
        "by_level": {lv: sum(1 for f in open_f if f["level"] == lv)
                     for lv in ("error", "warn", "info")},
        "waived": len(store.finding_list(status="waived")),
    }
