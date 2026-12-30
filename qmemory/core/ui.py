# -*- coding: utf-8 -*-
"""qmemory ui：生成单文件静态星图（无后端、无依赖、可直接双击打开）。

- 节点大小 = 亮度；颜色 = kind；边颜色 = 四类边；透明度/线宽 = 边权
- 点节点看「证据链」：claim / as_of / falsified_by / 星等 / 边
"""
from __future__ import annotations

import html
import json
from pathlib import Path

from . import graph, score


def render_html(store, today=None, title: str = "dsh-qMemory · 星图") -> str:
    data = graph.star_map(store, today=today)
    m = score.metrics(store, today=today)
    data["health"] = score.star_health(m)
    data["title"] = title
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    out = TEMPLATE.replace("__TITLE__", html.escape(title))
    out = out.replace("__DATA__", payload)
    return out


def write(store, out_path, today=None, title: str = "dsh-qMemory · 星图") -> Path:
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(render_html(store, today=today, title=title), encoding="utf-8", newline="\n")
    return p


TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>__TITLE__</title>
<style>
  :root { --ink:#1e293b; --muted:#64748b; --line:#e2e8f0; --bg:#f8fafc; --card:#ffffff; --brand:#4a7bff; }
  * { box-sizing: border-box; }
  body { margin:0; font-family: -apple-system, "Segoe UI", "Microsoft YaHei", sans-serif; color:var(--ink); background:var(--bg); }
  header { padding:14px 20px; background:var(--card); border-bottom:1px solid var(--line); display:flex; flex-wrap:wrap; gap:18px; align-items:baseline; }
  header h1 { font-size:17px; margin:0; }
  header .stat { font-size:12px; color:var(--muted); }
  header .stat b { color:var(--ink); font-size:14px; }
  main { display:flex; height:calc(100vh - 54px); min-height:480px; }
  #map { flex:1 1 auto; height:100%; background:var(--card); }
  aside { width:340px; flex:0 0 340px; border-left:1px solid var(--line); background:var(--card); overflow:auto; padding:14px 16px; }
  aside h2 { font-size:13px; color:var(--muted); font-weight:600; margin:0 0 8px; }
  .item { padding:6px 8px; border-radius:6px; cursor:pointer; font-size:12px; display:flex; justify-content:space-between; gap:8px; }
  .item:hover { background:#eef2ff; }
  .item .k { color:var(--brand); }
  .kv { font-size:12px; line-height:1.65; margin:4px 0; }
  .kv .lab { color:var(--muted); display:inline-block; min-width:72px; }
  .claim { font-size:13px; line-height:1.6; background:#f1f5f9; border-radius:6px; padding:8px 10px; margin:8px 0; white-space:pre-wrap; }
  .legend { font-size:11px; color:var(--muted); margin-top:12px; line-height:1.8; }
  .dot { display:inline-block; width:8px; height:8px; border-radius:50%; margin-right:4px; }
  .edgeitem { font-size:12px; margin:3px 0; }
  .node { cursor:pointer; }
  .hint { font-size:11px; color:var(--muted); }
</style>
</head>
<body>
<header>
  <h1 id="title">dsh-qMemory · 星图</h1>
  <span class="stat">节点 <b id="s-nodes">0</b></span>
  <span class="stat">边 <b id="s-edges">0</b></span>
  <span class="stat">星座 <b id="s-cons">0</b></span>
  <span class="stat">健康度 <b id="s-health">—</b></span>
  <span class="hint">节点大小 = 亮度 · 颜色 = kind · 边色 = 语义(蓝)/张力(红)/待解(黄)/共现(灰)</span>
</header>
<main>
  <svg id="map" viewBox="0 0 900 620" preserveAspectRatio="xMidYMid meet"></svg>
  <aside>
    <h2 id="panel-title">最亮的节点</h2>
    <div id="panel"></div>
  </aside>
</main>
<script id="data" type="application/json">__DATA__</script>
<script>
(function () {
  const D = JSON.parse(document.getElementById('data').textContent);
  const W = 900, H = 620;
  const KIND_COLOR = { judgment: '#4a7bff', fact: '#12a594', entity: '#8b5cf6', opinion: '#d97706', question: '#e0533d' };
  document.getElementById('title').textContent = D.title || 'dsh-qMemory · 星图';
  document.getElementById('s-nodes').textContent = D.nodes.length;
  document.getElementById('s-edges').textContent = D.edges.length;
  document.getElementById('s-cons').textContent = (D.constellations || []).length;
  document.getElementById('s-health').textContent = (D.health == null) ? '—' : D.health.toFixed(2);

  const nodes = D.nodes.map(function (n, i) {
    const a = (i / Math.max(1, D.nodes.length)) * Math.PI * 2;
    return Object.assign({}, n, { x: W / 2 + 230 * Math.cos(a), y: H / 2 + 200 * Math.sin(a), vx: 0, vy: 0 });
  });
  const byKey = new Map(nodes.map(function (n) { return [n.key, n]; }));
  const edges = D.edges.filter(function (e) { return byKey.has(e.a) && byKey.has(e.b); })
    .map(function (e) { return Object.assign({}, e, { w: Math.max(0.04, e.weight || 0) }); });

  function layout() {
    const iters = nodes.length > 120 ? 120 : 260;
    for (let it = 0; it < iters; it++) {
      for (let i = 0; i < nodes.length; i++) {
        for (let j = i + 1; j < nodes.length; j++) {
          const a = nodes[i], b = nodes[j];
          let dx = a.x - b.x, dy = a.y - b.y;
          let d2 = dx * dx + dy * dy + 0.01, d = Math.sqrt(d2);
          const f = 2200 / d2;
          dx /= d; dy /= d;
          a.vx += dx * f; a.vy += dy * f; b.vx -= dx * f; b.vy -= dy * f;
        }
      }
      for (const e of edges) {
        const a = byKey.get(e.a), b = byKey.get(e.b);
        let dx = b.x - a.x, dy = b.y - a.y;
        const d = Math.sqrt(dx * dx + dy * dy) + 0.01;
        const f = (d - 90) * 0.012 * (0.5 + e.w);
        dx /= d; dy /= d;
        a.vx += dx * f; a.vy += dy * f; b.vx -= dx * f; b.vy -= dy * f;
      }
      for (const n of nodes) {
        n.vx += (W / 2 - n.x) * 0.002; n.vy += (H / 2 - n.y) * 0.002;
        n.vx *= 0.85; n.vy *= 0.85; n.x += n.vx; n.y += n.vy;
        n.x = Math.max(24, Math.min(W - 24, n.x));
        n.y = Math.max(24, Math.min(H - 24, n.y));
      }
    }
  }

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c];
    });
  }
  const EDGE_COLOR = { semantic: '#4a7bff', tension: '#e0533d', pending: '#d9a400', cooccur: '#b8c0cc' };

  function draw() {
    const svg = document.getElementById('map');
    let s = '';
    for (const e of edges) {
      const a = byKey.get(e.a), b = byKey.get(e.b);
      const col = EDGE_COLOR[e.kind4] || '#94a3b8';
      s += '<line x1="' + a.x.toFixed(1) + '" y1="' + a.y.toFixed(1) + '" x2="' + b.x.toFixed(1) + '" y2="' + b.y.toFixed(1) +
        '" stroke="' + col + '" stroke-width="' + (0.6 + e.w * 2.5).toFixed(1) +
        '" stroke-opacity="' + Math.min(0.9, 0.15 + e.w * 0.8).toFixed(2) + '" />';
    }
    for (const n of nodes) {
      const r = 4 + 14 * (n.brightness || 0);
      const col = KIND_COLOR[n.kind] || '#64748b';
      const op = (n.stage === 'active') ? 0.85 : 0.35;
      s += '<g class="node" data-key="' + esc(n.key) + '">' +
        '<circle cx="' + n.x.toFixed(1) + '" cy="' + n.y.toFixed(1) + '" r="' + r.toFixed(1) +
        '" fill="' + col + '" fill-opacity="' + op + '"></circle>' +
        ((n.stars || 1) >= 4 ? '<text x="' + (n.x + r + 3).toFixed(1) + '" y="' + (n.y + 4).toFixed(1) +
          '" font-size="10" fill="#334155">' + esc(n.key) + '</text>' : '') +
        '<title>' + esc(n.key) + '</title></g>';
    }
    svg.innerHTML = s;
    svg.querySelectorAll('.node').forEach(function (el) {
      el.addEventListener('click', function () { show(el.getAttribute('data-key')); });
    });
  }

  function show(key) {
    const n = byKey.get(key);
    if (!n) return;
    const rel = edges.filter(function (e) { return e.a === key || e.b === key; });
    let h = '<div class="claim">' + esc(n.claim) + '</div>';
    h += '<div class="kv"><span class="lab">kind</span>' + esc(n.kind) + ' · ' + esc(n.stage) + '</div>';
    h += '<div class="kv"><span class="lab">星等 / 亮度</span>' + (n.stars || 1) + ' 星 / ' + Number(n.brightness || 0).toFixed(2) + '</div>';
    h += '<div class="kv"><span class="lab">as_of</span>' + esc(n.as_of || '—') + '</div>';
    h += '<div class="kv"><span class="lab">falsified_by</span>' + esc(n.falsified_by || '—') + '</div>';
    h += '<div class="kv"><span class="lab">verdict</span>' + esc(n.verdict || 'pending') + '</div>';
    h += '<div class="kv"><span class="lab">hits / shown</span>' + (n.hits || 0) + ' / ' + (n.shown || 0) + '</div>';
    h += '<div class="kv"><span class="lab">key</span><code>' + esc(n.key) + '</code></div>';
    h += '<h2 style="margin-top:12px">边（' + rel.length + '）</h2>';
    if (!rel.length) { h += '<div class="hint">尚无连接 — 可能是涌现候选（isolated）</div>'; }
    for (const e of rel) {
      const other = e.a === key ? e.b : e.a;
      const dir = e.a === key ? '→' : '←';
      h += '<div class="edgeitem">' + esc(e.rel) + ' ' + dir + ' <a href="#" data-go="' + esc(other) + '">' + esc(other) +
        '</a> <span class="hint">w ' + Number(e.weight || 0).toFixed(2) + ' · ' + esc(e.kind4) + '</span></div>';
    }
    document.getElementById('panel-title').textContent = key;
    const panel = document.getElementById('panel');
    panel.innerHTML = h;
    panel.querySelectorAll('a[data-go]').forEach(function (a) {
      a.addEventListener('click', function (ev) { ev.preventDefault(); show(a.getAttribute('data-go')); });
    });
  }

  function topList() {
    const top = nodes.slice().sort(function (a, b) { return (b.brightness || 0) - (a.brightness || 0); }).slice(0, 12);
    let h = '';
    for (const n of top) {
      h += '<div class="item" data-key="' + esc(n.key) + '"><span class="k">' + esc(n.key) +
        '</span><span>' + (n.stars || 1) + '★ ' + Number(n.brightness || 0).toFixed(2) + '</span></div>';
    }
    const panel = document.getElementById('panel');
    panel.innerHTML = h || '<div class="hint">空库：先 qmemory add</div>';
    panel.querySelectorAll('.item').forEach(function (el) {
      el.addEventListener('click', function () { show(el.getAttribute('data-key')); });
    });
  }

  if (nodes.length) { layout(); draw(); }
  topList();
})();
</script>
</body>
</html>
"""
