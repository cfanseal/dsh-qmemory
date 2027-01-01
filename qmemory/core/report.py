# -*- coding: utf-8 -*-
"""审计报告（0.6 判断台账）：节点 + 复核 + 断言 + 影响 + 修订链。

筛选口径（设计 §7.1）：
- --key / --scope 限定节点范围；范围外节点不进入 nodes。
- --since / --until 只过滤活动审计流：reviews.created_at、asserts.judged_at、
  impacts.created_at、uses.used_at、nodes.created_at/updated_at。
  没有 --key 时，也按“范围内有活动的节点”收窄 nodes；带 --key 时保留该
  key 及其 supersedes 链作为报告主体。
- --as-of 过滤 nodes.as_of（知识时效），与活跃时间不同；口径为 as_of >= 给定日期。
- --redact 把 review.evidence 正文替换为 [REDACTED]，保留 id / decision / 时间 / 结构信息。
"""
from __future__ import annotations

from .util import now_iso, to_date

REDACTED = "[REDACTED]"


def _in_range(ts, since: str | None, until: str | None) -> bool:
    if not since and not until:
        return True
    if not ts:
        return False
    d = str(ts)[:10]
    if since and d < str(since):
        return False
    if until and d > str(until):
        return False
    return True


def _family_keys(store, key: str) -> set[str]:
    keys = {key}
    frontier = [key]
    nodes = {n["key"]: n for n in store.node_list()}
    while frontier:
        k = frontier.pop()
        n = nodes.get(k)
        if not n:
            continue
        for nxt in (n.get("supersedes"), n.get("superseded_by")):
            if nxt and nxt not in keys and nxt in nodes:
                keys.add(nxt)
                frontier.append(nxt)
    return keys


def _activity_keys(store, since, until) -> set[str]:
    keys: set[str] = set()
    for n in store.node_list():
        if _in_range(n.get("created_at"), since, until) or _in_range(n.get("updated_at"), since, until):
            keys.add(n["key"])
    for r in store.conn.execute("SELECT key, created_at FROM reviews").fetchall():
        if _in_range(r["created_at"], since, until):
            keys.add(r["key"])
    for a in store.conn.execute("SELECT key, judged_at FROM asserts").fetchall():
        if a["key"] and _in_range(a["judged_at"], since, until):
            keys.add(a["key"])
    for u in store.conn.execute("SELECT key, used_at FROM uses").fetchall():
        if _in_range(u["used_at"], since, until):
            keys.add(u["key"])
    for i in store.conn.execute("SELECT source_key, target_key, created_at FROM impacts").fetchall():
        if _in_range(i["created_at"], since, until):
            keys.add(i["source_key"])
            keys.add(i["target_key"])
    for e in store.conn.execute("SELECT node_key, created_at FROM evidence").fetchall():
        if _in_range(e["created_at"], since, until):
            keys.add(e["node_key"])
    for o in store.conn.execute("SELECT node_key, created_at FROM outcomes").fetchall():
        if _in_range(o["created_at"], since, until):
            keys.add(o["node_key"])
    return keys


def _node_brief(n: dict) -> dict:
    fields = (
        "key", "kind", "scope", "title", "claim", "body", "stage", "as_of",
        "falsified_by", "verdict", "confidence", "hits", "shown", "rejected",
        "last_used", "revise_count", "supersedes", "superseded_by", "origin",
        "escape_flag", "archived_at", "archive_reason", "brightness", "stars", "degree",
        "created_at", "updated_at",
    )
    return {k: n.get(k) for k in fields}


def build_report(store, *, key: str | None = None, scope: str | None = None,
                 since: str | None = None, until: str | None = None,
                 as_of: str | None = None, redact: bool = False) -> dict:
    since = str(since).strip() if since else None
    until = str(until).strip() if until else None
    as_of = str(as_of).strip() if as_of else None
    key = str(key).strip() if key else None
    scope = str(scope).strip() if scope else None

    for label, value in (("since", since), ("until", until), ("as_of", as_of)):
        if value and to_date(value) is None:
            raise ValueError("%s 必须是 YYYY-MM-DD，收到 %r" % (label, value))

    all_nodes = store.node_list()
    by_key = {n["key"]: n for n in all_nodes}
    family: set[str] | None = None
    if key:
        family = _family_keys(store, key)
        if key not in by_key:
            raise KeyError("节点不存在：%s" % key)

    selected: list[dict] = []
    for n in all_nodes:
        if family is not None and n["key"] not in family:
            continue
        if scope and n.get("scope") != scope:
            continue
        if as_of and str(n.get("as_of") or "") < as_of:
            continue
        selected.append(n)

    if since or until:
        act = _activity_keys(store, since, until)
        if key:
            # 报告主体：即使是时间范围外创建，也保留其修订链。
            fam = family or {key}
            selected = [n for n in selected if n["key"] in fam or n["key"] in act]
        else:
            selected = [n for n in selected if n["key"] in act]

    sel_keys = {n["key"] for n in selected}
    # 范围收窄后，修订链只保留仍在范围内的节点；关系仍按 key 显式给出。
    nodes_out = [_node_brief(n) for n in selected]

    reviews = [dict(r) for r in store.conn.execute(
        "SELECT * FROM reviews ORDER BY id DESC").fetchall()
        if r["key"] in sel_keys and _in_range(r["created_at"], since, until)]
    asserts = [dict(a) for a in store.conn.execute(
        "SELECT * FROM asserts ORDER BY id DESC").fetchall()
        if a["key"] in sel_keys and _in_range(a["judged_at"], since, until)]
    impacts = []
    for r in store.conn.execute("SELECT * FROM impacts ORDER BY id DESC").fetchall():
        d = dict(r)
        if d["source_key"] not in sel_keys and d["target_key"] not in sel_keys:
            continue
        if not _in_range(d["created_at"], since, until):
            continue
        try:
            import json
            d["path"] = json.loads(d.get("path") or "[]")
        except (TypeError, ValueError):
            d["path"] = []
        impacts.append(d)
    uses = [dict(u) for u in store.conn.execute(
        "SELECT * FROM uses ORDER BY id DESC").fetchall()
        if u["key"] in sel_keys and _in_range(u["used_at"], since, until)]
    edges = [dict(e) for e in store.conn.execute(
        "SELECT * FROM edges ORDER BY id DESC").fetchall()
        if e["a"] in sel_keys and e["b"] in sel_keys]
    evidence = []
    for r in store.conn.execute(
            "SELECT e.*, s.title AS source_title, s.kind AS source_kind,"
            " s.url AS source_url, s.published_at AS source_published_at,"
            " s.grade AS source_grade, s.publisher AS source_publisher"
            " FROM evidence e LEFT JOIN sources s ON s.id=e.source_id"
            " ORDER BY e.id DESC").fetchall():
        d = dict(r)
        if d["node_key"] in sel_keys and _in_range(d["created_at"], since, until):
            evidence.append(d)
    source_ids = {e["source_id"] for e in evidence}
    all_sources = [dict(r) for r in store.conn.execute(
        "SELECT * FROM sources ORDER BY id DESC").fetchall()]
    sources = [s for s in all_sources if s["id"] in source_ids]
    outcomes = [dict(o) for o in store.conn.execute(
        "SELECT * FROM outcomes ORDER BY evaluated_at DESC, id DESC").fetchall()
        if o["node_key"] in sel_keys and _in_range(o["created_at"], since, until)]

    if redact:
        for r in reviews:
            r["evidence"] = REDACTED
        for e in evidence:
            e["quote"] = REDACTED
        for s in sources:
            s["content"] = REDACTED
        for o in outcomes:
            o["note"] = REDACTED

    revisions = [
        {k: n.get(k) for k in ("key", "claim", "stage", "verdict", "confidence",
                               "supersedes", "superseded_by", "created_at")}
        for n in selected
        if n.get("supersedes") or n.get("superseded_by")
    ]
    revisions.sort(key=lambda n: (n.get("created_at") or "", n["key"]))

    uses_summary = {
        "total": len(uses),
        "accepted": sum(1 for u in uses if u.get("outcome") == "accepted"),
        "rejected": sum(1 for u in uses if u.get("outcome") == "rejected"),
        "right": sum(1 for u in uses if u.get("right") == 1),
        "wrong": sum(1 for u in uses if u.get("right") == 0),
    }
    return {
        "schema": "qmemory.report.v1",
        "generated_at": now_iso(),
        "filters": {
            "key": key, "scope": scope, "since": since, "until": until,
            "as_of": as_of, "redact": bool(redact),
        },
        "counts": {
            "nodes": len(nodes_out), "reviews": len(reviews), "asserts": len(asserts),
            "impacts": len(impacts), "uses": len(uses), "edges": len(edges),
            "revisions": len(revisions), "sources": len(sources), "evidence": len(evidence),
            "outcomes": len(outcomes),
        },
        "nodes": nodes_out,
        "revisions": revisions,
        "reviews": reviews,
        "asserts": asserts,
        "impacts": impacts,
        "uses": uses,
        "uses_summary": uses_summary,
        "edges": edges,
        "sources": sources,
        "evidence": evidence,
        "outcomes": outcomes,
    }


def _fmt(v) -> str:
    if v is None:
        return ""
    if isinstance(v, list):
        return "; ".join(str(x) for x in v)
    return str(v)


def render_markdown(rep: dict) -> str:
    f = rep["filters"]
    lines: list[str] = []
    lines.append("# qMemory 判断台账审计报告")
    lines.append("")
    lines.append("- 生成时间：%s" % rep["generated_at"])
    lines.append("- 筛选：key=%s ｜ scope=%s ｜ since=%s ｜ until=%s ｜ as_of=%s ｜ redact=%s" % (
        f.get("key") or "-", f.get("scope") or "-", f.get("since") or "-",
        f.get("until") or "-", f.get("as_of") or "-", "yes" if f.get("redact") else "no"))
    c = rep["counts"]
    lines.append("- 数量：nodes %d ｜ reviews %d ｜ asserts %d ｜ impacts %d ｜ uses %d ｜ "
                 "sources %d ｜ evidence %d ｜ outcomes %d ｜ edges %d" % (
                     c["nodes"], c["reviews"], c["asserts"], c["impacts"], c["uses"],
                     c.get("sources", 0), c.get("evidence", 0), c.get("outcomes", 0), c["edges"]))
    lines.append("")
    lines.append("## 节点")
    if not rep["nodes"]:
        lines.append("（无）")
    for n in rep["nodes"]:
        lines.append("### %s" % n["key"])
        lines.append("- title：%s" % _fmt(n.get("title")))
        lines.append("- stage / verdict / confidence：%s / %s / %s" % (
            n.get("stage"), n.get("verdict"), n.get("confidence")))
        lines.append("- as_of：%s ｜ supersedes：%s ｜ superseded_by：%s" % (
            _fmt(n.get("as_of")), _fmt(n.get("supersedes")), _fmt(n.get("superseded_by"))))
        lines.append("- falsified_by：%s" % _fmt(n.get("falsified_by")))
        lines.append("- claim：%s" % _fmt(n.get("claim")))
        if n.get("body"):
            lines.append("- body：%s" % _fmt(n.get("body")))
        lines.append("")
    lines.append("## 复核（reviews）")
    if not rep["reviews"]:
        lines.append("（无）")
    for r in rep["reviews"]:
        lines.append("- #%s %s：%s（%s→%s）｜ actor=%s requested_by=%s ｜ %s" % (
            r.get("id"), r.get("key"), r.get("decision"), r.get("previous_verdict"),
            r.get("next_verdict"), r.get("actor"), r.get("requested_by"), r.get("created_at")))
        if r.get("assert_id") is not None:
            lines.append("  - assert_id=%s ｜ due_after=%s ｜ confidence_after=%s" % (
                r.get("assert_id"), _fmt(r.get("due_after")), _fmt(r.get("confidence_after"))))
        lines.append("  - evidence：%s" % _fmt(r.get("evidence")))
        if r.get("note"):
            lines.append("  - note：%s" % _fmt(r.get("note")))
    lines.append("")
    lines.append("## 断言（asserts）")
    if not rep["asserts"]:
        lines.append("（无）")
    for a in rep["asserts"]:
        lines.append("- #%s %s：%s ｜ due=%s ｜ status=%s ｜ judged_at=%s ｜ migrated_from=%s" % (
            a.get("id"), _fmt(a.get("key")), a.get("text"), a.get("due"), a.get("status"),
            _fmt(a.get("judged_at")), _fmt(a.get("migrated_from"))))
        if a.get("note"):
            lines.append("  - note：%s" % _fmt(a.get("note")))
    lines.append("")
    lines.append("## 影响（impacts）")
    if not rep["impacts"]:
        lines.append("（无）")
    for i in rep["impacts"]:
        lines.append("- #%s %s→%s ｜ reason=%s ｜ status=%s ｜ depth=%s ｜ source_ref=%s ｜ %s" % (
            i.get("id"), i.get("source_key"), i.get("target_key"), i.get("reason"),
            i.get("status"), i.get("depth"), _fmt(i.get("source_ref")), i.get("created_at")))
        lines.append("  - path：%s" % _fmt(i.get("path")))
        if i.get("resolved_at") or i.get("resolved_by"):
            lines.append("  - resolved：%s by %s" % (
                _fmt(i.get("resolved_at")), _fmt(i.get("resolved_by"))))
    lines.append("")
    lines.append("## 采用（uses）")
    lines.append("- 合计 %d：accepted %d ｜ rejected %d ｜ 判对 %d ｜ 判错 %d" % (
        rep["uses_summary"]["total"], rep["uses_summary"]["accepted"],
        rep["uses_summary"]["rejected"], rep["uses_summary"]["right"],
        rep["uses_summary"]["wrong"]))
    for u in rep["uses"]:
        lines.append("- #%s %s ｜ %s ｜ right=%s ｜ %s ｜ %s" % (
            u.get("id"), u.get("key"), u.get("outcome"), _fmt(u.get("right")),
            u.get("used_at"), _fmt(u.get("purpose"))))
    lines.append("")
    lines.append("## 来源（sources）")
    if not rep.get("sources"):
        lines.append("（无）")
    for s in rep.get("sources") or []:
        lines.append("- #%s [%s/%s] %s ｜ %s ｜ published=%s ｜ url=%s ｜ tags=%s" % (
            s.get("id"), s.get("grade"), s.get("kind"), s.get("title"),
            _fmt(s.get("publisher")), _fmt(s.get("published_at")), _fmt(s.get("url")),
            _fmt(s.get("tags"))))
        if s.get("content"):
            lines.append("  - content：%s" % _fmt(s.get("content"))[:2000])
    lines.append("")
    lines.append("## 证据（evidence）")
    if not rep.get("evidence"):
        lines.append("（无）")
    for e in rep.get("evidence") or []:
        lines.append("- #%s %s ↔ source #%s（%s）｜ stance=%s ｜ weight=%s ｜ locator=%s" % (
            e.get("id"), e.get("node_key"), e.get("source_id"), _fmt(e.get("source_title")),
            e.get("stance"), _fmt(e.get("weight")), _fmt(e.get("locator"))))
        lines.append("  - quote：%s" % _fmt(e.get("quote")))
        if e.get("note"):
            lines.append("  - note：%s" % _fmt(e.get("note")))
    lines.append("")
    lines.append("## 结果（outcomes）")
    if not rep.get("outcomes"):
        lines.append("（无）")
    for o in rep.get("outcomes") or []:
        lines.append("- #%s %s [%s] %s ｜ evaluated=%s ｜ return=%s ｜ benchmark=%s ｜ alpha=%s ｜ drawdown=%s ｜ catalyst=%s" % (
            o.get("id"), o.get("node_key"), _fmt(o.get("horizon")), o.get("outcome"),
            _fmt(o.get("evaluated_at")), _fmt(o.get("return_pct")),
            _fmt(o.get("benchmark_return_pct")), _fmt(o.get("alpha_pct")),
            _fmt(o.get("max_drawdown_pct")), _fmt(o.get("catalyst_hit"))))
        if o.get("note"):
            lines.append("  - note：%s" % _fmt(o.get("note")))
    lines.append("")
    lines.append("## 修订链")
    if not rep["revisions"]:
        lines.append("（无）")
    for n in rep["revisions"]:
        lines.append("- %s（stage=%s verdict=%s confidence=%s）：supersedes=%s ｜ superseded_by=%s" % (
            n["key"], n.get("stage"), n.get("verdict"), n.get("confidence"),
            _fmt(n.get("supersedes")), _fmt(n.get("superseded_by"))))
    lines.append("")
    lines.append("## 边")
    if not rep["edges"]:
        lines.append("（无）")
    for e in rep["edges"]:
        lines.append("- #%s %s -[%s/%s, %s]-> %s" % (
            e.get("id"), e.get("a"), e.get("rel"), e.get("kind4"),
            e.get("direction"), e.get("b")))
    lines.append("")
    return "\n".join(lines)
