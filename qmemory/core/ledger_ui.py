# -*- coding: utf-8 -*-
"""判断台账页（0.7）：单文件离线 HTML。

内容：队列 + 节点 + reviews + asserts + impacts + uses + 修订链 + 校准摘要。
不读网络、不写数据库；数据来自 report.build_report / review.review_queue /
calibration.report / score.report。
"""
from __future__ import annotations

import html
from pathlib import Path

from . import calibration, report, review, score


def _e(v) -> str:
    if v is None:
        return "—"
    if isinstance(v, (list, dict)):
        import json
        v = json.dumps(v, ensure_ascii=False)
    return html.escape(str(v))


def _table(headers, rows) -> str:
    th = "".join("<th>%s</th>" % _e(h) for h in headers)
    body = []
    for row in rows:
        body.append("<tr>" + "".join("<td>%s</td>" % _e(c) for c in row) + "</tr>")
    if not body:
        body.append('<tr><td class="empty" colspan="%d">（无）</td></tr>' % len(headers))
    return '<table class="filterable"><thead><tr>%s</tr></thead><tbody>%s</tbody></table>' % (
        th, "".join(body))


def _path(path) -> str:
    if not isinstance(path, list) or not path:
        return ""
    return " → ".join("%s-[%s]->%s" % (p.get("from"), p.get("rel"), p.get("to"))
                       for p in path)


def render_html(store, title: str = "qMemory · 判断台账") -> str:
    rep = report.build_report(store)
    q = review.review_queue(store)
    cal = calibration.report(store)
    metrics = score.report(store)

    nodes_rows = [[
        n.get("key"), n.get("stage"), n.get("verdict"), n.get("confidence"),
        n.get("kind"), n.get("title") or "", n.get("claim"), n.get("as_of"),
        n.get("falsified_by"), n.get("archive_reason"),
    ] for n in rep["nodes"]]
    review_rows = [[
        r.get("id"), r.get("key"), r.get("decision"),
        "%s → %s" % (r.get("previous_verdict"), r.get("next_verdict")),
        r.get("actor"), r.get("requested_by"), r.get("evidence"), r.get("note"),
        r.get("confidence_after"), r.get("due_after"), r.get("created_at"),
    ] for r in rep["reviews"]]
    assert_rows = [[
        a.get("id"), a.get("key"), a.get("due"), a.get("status"), a.get("text"),
        a.get("judged_at"), a.get("migrated_from"), a.get("note"),
    ] for a in rep["asserts"]]
    impact_rows = [[
        i.get("id"), i.get("source_key"), i.get("target_key"), i.get("reason"),
        i.get("status"), i.get("depth"), _path(i.get("path")), i.get("source_ref"),
        i.get("created_at"), i.get("resolved_by"),
    ] for i in rep["impacts"]]
    use_rows = [[
        u.get("id"), u.get("key"), u.get("outcome"), u.get("right"),
        u.get("purpose"), u.get("used_at"),
    ] for u in rep["uses"]]
    rev_rows = [[
        r.get("key"), r.get("stage"), r.get("verdict"), r.get("confidence"),
        r.get("supersedes"), r.get("superseded_by"), r.get("claim"),
    ] for r in rep["revisions"]]
    source_rows = [[
        s.get("id"), s.get("grade"), s.get("kind"), s.get("title"), s.get("publisher"),
        s.get("published_at"), s.get("url"), s.get("tags"),
        (s.get("content") or "")[:1000],
    ] for s in rep.get("sources") or []]
    evidence_rows = [[
        e.get("id"), e.get("node_key"), e.get("source_id"), e.get("source_title"),
        e.get("stance"), e.get("weight"), e.get("locator"), e.get("quote"),
        e.get("note"), e.get("created_at"),
    ] for e in rep.get("evidence") or []]
    outcome_rows = [[
        o.get("id"), o.get("node_key"), o.get("horizon"), o.get("evaluated_at"),
        o.get("outcome"), o.get("return_pct"), o.get("benchmark_return_pct"),
        o.get("alpha_pct"), o.get("max_drawdown_pct"), o.get("catalyst_hit"),
        o.get("note"),
    ] for o in rep.get("outcomes") or []]
    open_rows = [[
        i.get("id"), i.get("source_key"), i.get("target_key"), i.get("reason"),
        i.get("depth"), _path(i.get("path")), i.get("source_ref"), i.get("created_at"),
    ] for i in q["open_impacts"]]
    due_rows = [[
        a.get("id"), a.get("key"), a.get("due"), a.get("text"), a.get("status"),
    ] for a in q["due_asserts"]]
    stale_rows = [[
        n.get("key"), n.get("as_of"), n.get("verdict"), n.get("title"),
    ] for n in q["stale_nodes"]]
    orphan_rows = [[
        a.get("id"), a.get("key"), a.get("due"), a.get("text"),
    ] for a in q["orphaned_asserts"]]
    cal_rows = [[
        b.get("lo"), b.get("hi"), b.get("n"), b.get("avg_confidence"),
        b.get("outcome_rate"), b.get("gap"),
    ] for b in cal["bins"]]

    cards = [
        ("节点", rep["counts"]["nodes"]), ("复核", rep["counts"]["reviews"]),
        ("断言", rep["counts"]["asserts"]), ("影响", rep["counts"]["impacts"]),
        ("来源", rep["counts"].get("sources", 0)), ("证据", rep["counts"].get("evidence", 0)),
        ("结果", rep["counts"].get("outcomes", 0)),
        ("队列", q["counts"]["total"]), ("未收口影响", q["counts"]["open_impacts"]),
        ("Brier", "—" if cal["brier"] is None else "%.3f" % cal["brier"]),
        ("校准样本", cal["n"]),
    ]
    card_html = "".join('<div class="card"><b>%s</b><span>%s</span></div>' % (
        _e(v), _e(k)) for k, v in cards)

    sections = [
        ("复核队列", "queue", (
            "<h3>open impacts</h3>" + _table(
                ["id", "source", "target", "reason", "depth", "path", "source_ref", "created"],
                open_rows) +
            "<h3>到期断言</h3>" + _table(["id", "key", "due", "text", "status"], due_rows) +
            "<h3>stale 节点</h3>" + _table(["key", "as_of", "verdict", "title"], stale_rows) +
            "<h3>孤儿断言</h3>" + _table(["id", "key", "due", "text"], orphan_rows)
        )),
        ("节点", "nodes", _table(
            ["key", "stage", "verdict", "confidence", "kind", "title", "claim", "as_of",
             "falsified_by", "archive_reason"], nodes_rows)),
        ("复核（reviews）", "reviews", _table(
            ["id", "key", "decision", "verdict", "actor", "requested_by", "evidence", "note",
             "confidence_after", "due_after", "created"], review_rows)),
        ("断言（asserts）", "asserts", _table(
            ["id", "key", "due", "status", "text", "judged_at", "migrated_from", "note"],
            assert_rows)),
        ("影响（impacts）", "impacts", _table(
            ["id", "source", "target", "reason", "status", "depth", "path", "source_ref",
             "created", "resolved_by"], impact_rows)),
        ("来源（sources）", "sources", _table(
            ["id", "grade", "kind", "title", "publisher", "published_at", "url", "tags",
             "content"], source_rows)),
        ("证据（evidence）", "evidence", _table(
            ["id", "node", "source_id", "source_title", "stance", "weight", "locator",
             "quote", "note", "created"], evidence_rows)),
        ("结果（outcomes）", "outcomes", _table(
            ["id", "node", "horizon", "evaluated_at", "outcome", "return_pct",
             "benchmark_pct", "alpha_pct", "drawdown_pct", "catalyst_hit", "note"],
            outcome_rows)),
        ("采用（uses）", "uses", _table(
            ["id", "key", "outcome", "right", "purpose", "used_at"], use_rows)),
        ("修订链", "revisions", _table(
            ["key", "stage", "verdict", "confidence", "supersedes", "superseded_by", "claim"],
            rev_rows)),
        ("置信度校准", "calibration", _table(
            ["lo", "hi", "n", "avg_confidence", "outcome_rate", "gap"], cal_rows) +
            '<p class="muted">%s</p>' % _e(cal["formula"])),
    ]
    sections_html = "".join(
        '<section class="block" data-section="%s"><h2>%s</h2>%s</section>' % (
            _e(key), _e(title), body) for title, key, body in sections)

    health = metrics.get("health")
    metrics_html = '<div class="metrics">' + "".join(
        '<div class="metric" data-metric="%s"><span>%s <code>%s</code></span><b>%s</b></div>' % (
            _e(name), _e(m.get("label")), _e(name),
            _e("—" if m.get("value") is None else m.get("value")))
        for name, m in metrics["metrics"].items()) + "</div>"

    return TEMPLATE.replace("__TITLE__", _e(title)).replace(
        "__CARDS__", card_html).replace("__SECTIONS__", sections_html).replace(
        "__METRICS__", metrics_html).replace(
        "__HEALTH__", _e("—" if health is None else "%.3f" % health)).replace(
        "__GEN__", _e(rep["generated_at"]))


def write(store, out_path, title: str = "qMemory · 判断台账") -> Path:
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(render_html(store, title=title), encoding="utf-8", newline="\n")
    return p


TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>__TITLE__</title>
<style>
  :root { --ink:#1e293b; --muted:#64748b; --line:#e2e8f0; --bg:#f8fafc; --card:#fff; --brand:#4a7bff; }
  * { box-sizing: border-box; }
  body { margin:0; font-family:-apple-system,"Segoe UI","Microsoft YaHei",sans-serif; color:var(--ink); background:var(--bg); }
  header { padding:14px 20px; background:var(--card); border-bottom:1px solid var(--line); display:flex; gap:18px; align-items:baseline; flex-wrap:wrap; }
  header h1 { margin:0; font-size:17px; } .muted { color:var(--muted); font-size:12px; }
  main { max-width:1400px; margin:0 auto; padding:16px 20px 40px; }
  .cards { display:grid; grid-template-columns:repeat(auto-fit,minmax(120px,1fr)); gap:10px; margin-bottom:14px; }
  .card { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:10px 12px; }
  .card b { display:block; font-size:22px; } .card span { font-size:12px; color:var(--muted); }
  .toolbar { display:flex; gap:10px; flex-wrap:wrap; align-items:center; margin:14px 0; }
  input { width:min(460px,100%); padding:8px 10px; border:1px solid var(--line); border-radius:8px; font-size:14px; }
  section.block { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:12px 14px; margin-bottom:14px; }
  section.block h2 { font-size:15px; margin:0 0 10px; } section.block h3 { font-size:13px; color:var(--muted); margin:14px 0 6px; }
  table { width:100%; border-collapse:collapse; font-size:12px; } th,td { text-align:left; vertical-align:top; padding:6px 8px; border-bottom:1px solid var(--line); white-space:pre-wrap; word-break:break-word; }
  th { color:var(--muted); font-weight:600; } .empty { color:var(--muted); }
  .metric { display:inline-block; min-width:120px; margin:0 16px 8px 0; font-size:12px; } .metric span { color:var(--muted); display:block; } .metric b { font-size:15px; }
  .hidden { display:none; }
</style>
</head>
<body>
<header>
  <h1>__TITLE__</h1>
  <span class="muted">生成时间 __GEN__</span>
  <span class="muted">健康度 __HEALTH__</span>
  <span class="muted">源：.qmemory/qMemory.db（只读展示）</span>
</header>
<main>
  <div class="cards">__CARDS__</div>
  <div class="toolbar"><input id="filter" type="search" placeholder="筛选：key / claim / 证据 / 决策 / actor …" /><span id="count" class="muted"></span></div>
  <section class="block"><h2>指标摘要</h2>__METRICS__</section>
  __SECTIONS__
  <p class="muted">离线单文件；不执行外部脚本，不读取网络。完整的 JSON/Markdown 审计可用 <code>qmemory report</code> 生成。</p>
</main>
<script>
(function () {
  const input = document.getElementById('filter');
  const rows = Array.from(document.querySelectorAll('table.filterable tbody tr'));
  const count = document.getElementById('count');
  function apply() {
    const q = (input.value || '').trim().toLowerCase();
    let n = 0;
    for (const tr of rows) {
      const hit = !q || tr.textContent.toLowerCase().includes(q);
      tr.classList.toggle('hidden', !hit);
      if (hit) n++;
    }
    count.textContent = q ? ('可见 ' + n + ' 行') : '';
  }
  input.addEventListener('input', apply);
})();
</script>
</body>
</html>
"""
