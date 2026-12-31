# -*- coding: utf-8 -*-
"""qmemory serve（0.5）：本地管理台 —— 只绑 127.0.0.1、token、0 依赖。

- 线程模型（QM-44）：每个请求一条短连接（读 Store(readonly=True) / 写 Store()）——
  不跨线程共享 Store；写路径用全局锁串行。
- 鉴权：非 GET/HEAD 必须带 `X-QMemory-Token`（hmac.compare_digest）；--read-only 下 403；
  Host 白名单防 DNS rebinding（QM-52 对非 loopback 绑定也放行绑定地址）。
- 写后统一 graph.refresh（QM-48）；审计台账 .qmemory/audit.log（trail，sha 链）。
"""
from __future__ import annotations

import hmac
import json
import os
import secrets
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import (__version__, audit, config, emerge, feedback, graph, recall, revise,
               score, trail, verify)
from .store import Store

_LOCK = threading.Lock()


def _token_from(arg_token: str | None = None) -> str:
    env = (os.environ.get("QMEMORY_ADMIN_TOKEN") or "").strip()
    if env:
        return env
    if arg_token:
        return arg_token
    p = config.home_dir() / "admin_token"
    try:
        if p.exists():
            t = p.read_text(encoding="utf-8").strip()
            if t:
                return t
        p.parent.mkdir(parents=True, exist_ok=True)
        t = secrets.token_urlsafe(24)
        p.write_text(t, encoding="utf-8")
        return t
    except OSError:
        return secrets.token_urlsafe(24)


def _pick_port(host: str, port: int, tries: int = 20) -> int:
    for i in range(tries):
        p = port + i
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            s.bind((host, p))
            s.close()
            return p
        except OSError:
            s.close()
    raise OSError("没有空闲端口（%d 起试了 %d 个）" % (port, tries))


class _Server(ThreadingHTTPServer):
    daemon_threads = True
    # QM-49：Windows 上 SO_REUSEADDR 会允许重复绑定同一端口 → 关掉
    allow_reuse_address = (os.name != "nt")


class Handler(BaseHTTPRequestHandler):
    server_version = "qmemory-admin/" + __version__
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):  # noqa: A003
        pass

    # ── 基础 ────────────────────────────────────────────────
    def _send(self, code: int, body: bytes, ctype: str = "text/html; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(body)
        except OSError:
            pass

    def _json(self, code: int, obj) -> None:
        self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"),
                   "application/json; charset=utf-8")

    def _host_ok(self) -> bool:
        host = (self.headers.get("Host") or "").strip().lower()
        hostname = host.rsplit(":", 1)[0] if ":" in host else host
        return hostname in self.server.qm["hosts"]  # type: ignore[attr-defined]

    def _auth(self) -> bool:
        tok = self.headers.get("X-QMemory-Token") or ""
        return hmac.compare_digest(tok, self.server.qm["token"])  # type: ignore[attr-defined]

    def _body(self) -> dict:
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n <= 0:
                return {}
            return json.loads(self.rfile.read(n).decode("utf-8") or "{}")
        except Exception:  # noqa: BLE001
            return {}

    def _st(self, readonly: bool = True) -> Store:
        return Store(self.server.qm["db"], readonly=readonly)  # type: ignore[attr-defined]

    # ── GET ─────────────────────────────────────────────────
    def do_GET(self):  # noqa: N802
        if not self._host_ok():
            return self._json(403, {"error": "bad host"})
        u = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(u.query)
        if u.path in ("/", "/index.html"):
            html = (HTML.replace("__TOKEN__", self.server.qm["token"])  # type: ignore[attr-defined]
                        .replace("__READONLY__", "true" if self.server.qm["readonly"] else "false"))  # type: ignore[attr-defined]
            return self._send(200, html.encode("utf-8"))
        try:
            if u.path == "/api/overview":
                return self._overview()
            if u.path == "/api/graph":
                st = self._st()
                try:
                    return self._json(200, graph.star_map(st))
                finally:
                    st.close()
            if u.path == "/api/search":
                q = (qs.get("q") or [""])[0]
                k = int((qs.get("k") or ["6"])[0] or 6)
                st = self._st()
                try:
                    # QM-46：只读路径不许 record_shown（写库）
                    return self._json(200, recall.recall(st, q, k=k, record_shown=False))
                finally:
                    st.close()
            if u.path == "/api/node":
                key = (qs.get("key") or [""])[0]
                st = self._st()
                try:
                    n = st.node_get(key)
                    if n is None:
                        return self._json(404, {"error": "no such key"})
                    return self._json(200, {"node": n, "edges": st.edge_list(key=key)})
                finally:
                    st.close()
            if u.path == "/api/system":
                st = self._st()
                try:
                    return self._json(200, {
                        "version": __version__, "path": st.path,
                        "schema_version": st.schema_version(),
                        "counts": st.counts(), "today": __import__("datetime").date.today().isoformat(),
                    })
                finally:
                    st.close()
            return self._json(404, {"error": "not found"})
        except Exception as e:  # noqa: BLE001
            return self._json(500, {"error": str(e)})

    def _overview(self) -> None:
        st = self._st()
        try:
            rep = score.report(st)
            counts = st.counts()
            due = len(verify.due_assertions(st))
            top = sorted(st.node_list(stage=("active", "settled")),
                         key=lambda n: -(n.get("brightness") or 0))[:8]
            out = {
                "version": __version__, "db": st.path, "counts": counts,
                "health": rep.get("health"), "due": due,
                "top": [{k: n.get(k) for k in
                         ("key", "title", "kind", "brightness", "stars", "verdict", "scope")}
                        for n in top],
                "recent_uses": st.use_list(limit=8),
            }
            return self._json(200, out)
        finally:
            st.close()

    # ── POST（写；需 token，且 --read-only 下 403）────────────
    def do_POST(self):  # noqa: N802
        if not self._host_ok():
            return self._json(403, {"error": "bad host"})
        if self.server.qm["readonly"]:  # type: ignore[attr-defined]
            return self._json(403, {"error": "read-only"})
        if not self._auth():
            return self._json(403, {"error": "bad token"})
        u = urllib.parse.urlparse(self.path)
        body = self._body()
        try:
            with _LOCK:
                st = self._st(readonly=False)
                try:
                    return self._post_route(st, u.path, body)
                finally:
                    st.close()
        except (ValueError, KeyError) as e:
            return self._json(400, {"error": str(e)[:300]})
        except Exception as e:  # noqa: BLE001
            return self._json(500, {"error": str(e)[:300]})

    def _post_route(self, st: Store, path: str, body: dict):
        if path == "/api/add":
            r = revise.remember(
                st, body.get("claim") or "", key=body.get("key"), trigger=body.get("trigger"),
                as_of=body.get("as_of"), falsified_by=body.get("falsified_by"),
                scope=body.get("scope") or "project",
                allow_missing=bool(body.get("allow_missing")))
            graph.refresh(st)
            trail.append(st.path, "admin.add", key=r["node"]["key"])
            return self._json(200, {"ok": True, "key": r["node"]["key"],
                                    "conflicts": r["conflicts"]})
        if path == "/api/use":
            r = feedback.use(st, body.get("key") or "", body.get("outcome") or "accepted")
            graph.refresh(st)
            trail.append(st.path, "admin.use", key=body.get("key"),
                         outcome=body.get("outcome") or "accepted")
            return self._json(200, {"ok": True, "use": r})
        if path == "/api/revise":
            r = revise.revise(st, body.get("key") or "", note=body.get("note") or "",
                              new_claim=body.get("new_claim"))
            graph.refresh(st)
            trail.append(st.path, "admin.revise", key=body.get("key"),
                         new_key=r.get("new_key"))
            return self._json(200, {"ok": True, "result": r})
        if path == "/api/assert/judge":
            r = verify.judge_assertion(st, int(body.get("id") or 0),
                                       body.get("status") or "true",
                                       note=body.get("note") or "")
            graph.refresh(st)
            trail.append(st.path, "admin.assert.judge", id=body.get("id"),
                         status=body.get("status"))
            return self._json(200, {"ok": True, "assert": r})
        if path == "/api/audit/run":
            r = audit.run(st)
            return self._json(200, {"ok": True, "total": r["total"],
                                    "by_level": r["by_level"]})
        return self._json(404, {"error": "not found"})


def make_server(db_path, host: str = "127.0.0.1", port: int = 0, *,
                readonly: bool = False, token: str | None = None):
    """建服务（不 serve）：返回 (srv, token)。测试里用它 bind 0 端口。"""
    token = _token_from(token)
    if port:
        port = _pick_port(host, int(port))
    srv = _Server((host, 0 if not port else port), Handler)
    actual = srv.server_address[1]
    hosts = {"127.0.0.1", "localhost", "::1", "[::1]"}
    if host not in ("127.0.0.1", "localhost", "::1"):
        hosts.add(host)
    srv.qm = {"db": str(db_path), "token": token, "readonly": bool(readonly),
              "hosts": hosts, "port": actual, "host": host}
    return srv, token


def _pidfile(db_path) -> Path:
    return Path(str(db_path)).parent / "serve.pid"


def _logfile(db_path) -> Path:
    return Path(str(db_path)).parent / "serve.log"


def _detach_launch(db_path, host: str, port: int, readonly: bool, token: str | None) -> int:
    """真正脱离会话的后台进程（不挂 tool 的 background job；不占「运行中」）。

    子进程 detached + 日志写 .qmemory/serve.log + pid 写 .qmemory/serve.pid；
    停：qmemory serve --stop。
    """
    pf = _pidfile(db_path)
    if pf.exists():
        try:
            old = json.loads(pf.read_text(encoding="utf-8"))
            os.kill(int(old.get("pid", 0)), 0)
            print("⚠ 已有一个 serve 在跑（pid=%s，%s）—— 先 `qmemory serve --stop`" % (
                old.get("pid"), old.get("url")))
            return 1
        except (OSError, ValueError):
            pass          # pid 已死 → 覆盖
    real_port = _pick_port(host, int(port or 8765))
    args = [sys.executable, "-X", "utf8", "-m", "qmemory", "serve",
            "--port", str(real_port), "--host", host, "--db", str(db_path)]
    if readonly:
        args.append("--read-only")
    if token:
        args += ["--token", token]
    log = open(_logfile(db_path), "a", encoding="utf-8")
    try:
        if os.name == "nt":
            flags = (getattr(subprocess, "DETACHED_PROCESS", 0)
                     | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
            p = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT,
                                 stdin=subprocess.DEVNULL, creationflags=flags, close_fds=True)
        else:
            p = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT,
                                 stdin=subprocess.DEVNULL, start_new_session=True)
    finally:
        log.close()
    url = "http://%s:%d/" % ("127.0.0.1" if host in ("0.0.0.0", "::") else host, real_port)
    time.sleep(0.5)
    pf.write_text(json.dumps({"pid": p.pid, "port": real_port, "host": host,
                              "url": url, "started": time.strftime("%Y-%m-%d %H:%M:%S")},
                             ensure_ascii=False), encoding="utf-8")
    print("✅ 管理台已 detach 启动（不占本会话）：%s  pid=%d" % (url, p.pid))
    print("   token：%s" % _token_from(token))
    print("   日志：%s ｜ 停止：qmemory serve --stop" % _logfile(db_path))
    return 0


def _detach_stop(db_path) -> int:
    pf = _pidfile(db_path)
    if not pf.exists():
        print("没有 pid 文件（可能没在后台跑）")
        return 0
    try:
        d = json.loads(pf.read_text(encoding="utf-8"))
        pid = int(d.get("pid") or 0)
    except (ValueError, OSError):
        pid = 0
    if pid:
        try:
            os.kill(pid, signal.SIGTERM)
            print("已停止 serve：pid=%d" % pid)
        except OSError as e:
            print("停止失败（可能已退出）：%s" % e)
    try:
        pf.unlink()
    except OSError:
        pass
    return 0


def serve(db_path, host: str = "127.0.0.1", port: int = 8765, *,
          readonly: bool = False, token: str | None = None,
          cwd: str | None = None, open_browser: bool = False,
          detach: bool = False, stop: bool = False) -> int:
    if stop:
        return _detach_stop(db_path)
    if detach:
        return _detach_launch(db_path, host, port, readonly, token)
    if host not in ("127.0.0.1", "localhost", "::1"):
        print("⚠ 绑定到非 loopback（%s）—— 请确认网络环境可信" % host)
    srv, tok = make_server(db_path, host, port, readonly=readonly, token=token)
    url = "http://%s:%d/" % ("127.0.0.1" if host in ("0.0.0.0", "::") else host,
                             srv.server_address[1])
    print("qMemory 管理台：%s" % url)
    print("  token：%s" % tok)
    print("  只读：%s ｜ 库：%s" % ("是" if readonly else "否", db_path))
    if open_browser:
        try:
            webbrowser.open(url)
        except Exception:  # noqa: BLE001
            pass
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


HTML = r"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>qMemory 管理台</title>
<style>
:root{--ink:#1e293b;--muted:#64748b;--line:#e2e8f0;--bg:#f8fafc;--card:#fff;--brand:#4a7bff}
*{box-sizing:border-box} body{margin:0;font-family:-apple-system,"Segoe UI","Microsoft YaHei",sans-serif;color:var(--ink);background:var(--bg)}
header{padding:12px 20px;background:var(--card);border-bottom:1px solid var(--line);display:flex;gap:16px;align-items:baseline;flex-wrap:wrap}
header h1{margin:0;font-size:17px} .muted{color:var(--muted);font-size:12px}
nav{padding:8px 20px;background:var(--card);border-bottom:1px solid var(--line);display:flex;gap:6px;flex-wrap:wrap}
nav button{border:1px solid var(--line);background:#fff;padding:6px 14px;border-radius:999px;cursor:pointer;font-size:13px}
nav button.on{background:var(--brand);border-color:var(--brand);color:#fff}
main{padding:18px 20px;max-width:1200px;margin:0 auto}
section{display:none} section.on{display:block}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.card b{display:block;font-size:22px} .card span{font-size:12px;color:var(--muted)}
table{width:100%;border-collapse:collapse;font-size:13px;background:var(--card)}
th,td{text-align:left;padding:7px 10px;border-bottom:1px solid var(--line)}
th{color:var(--muted);font-weight:600}
input[type=text]{padding:7px 10px;border:1px solid var(--line);border-radius:8px;font-size:14px;width:min(420px,100%)}
button.act{border:1px solid var(--line);background:#fff;border-radius:8px;padding:5px 10px;cursor:pointer;font-size:12px}
button.act:hover{border-color:var(--brand);color:var(--brand)}
svg#map{width:100%;height:460px;background:var(--card);border:1px solid var(--line);border-radius:10px}
.legend{font-size:11px;color:var(--muted);margin-top:6px}
pre{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px;overflow:auto;font-size:12px}
.row{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-bottom:12px}
.tag{display:inline-block;font-size:11px;padding:1px 7px;border-radius:999px;background:#eef2ff;color:#4a7bff}
.banner{padding:8px 14px;background:#fff7e6;border:1px solid #f5d48a;border-radius:8px;font-size:12px;margin-bottom:12px}
</style></head>
<body>
<header><h1>qMemory 管理台</h1><span class="muted" id="db">…</span><span class="muted" id="ver"></span></header>
<div id="ro" class="banner" style="display:none">只读模式：所有写操作 403</div>
<nav>
  <button class="on" data-tab="overview">总览</button>
  <button data-tab="graph">星图</button>
  <button data-tab="search">检索</button>
  <button data-tab="system">系统</button>
</nav>
<main>
  <section id="tab-overview" class="on">
    <div class="cards" id="cards"></div>
    <h3 style="font-size:14px;margin:18px 0 6px">最亮节点</h3><div id="top"></div>
    <h3 style="font-size:14px;margin:18px 0 6px">最近采用</h3><div id="uses"></div>
  </section>
  <section id="tab-graph">
    <div class="row"><span class="muted">点节点看详情</span></div>
    <svg id="map" viewBox="0 0 900 460" preserveAspectRatio="xMidYMid meet"></svg>
    <div class="legend">大小=亮度 · 颜色=kind · 边色：语义蓝 / 张力红 / 待解黄 / 共现灰</div>
    <div id="nodebox" style="margin-top:10px"></div>
  </section>
  <section id="tab-search">
    <div class="row"><input id="q" type="text" placeholder="检索 qMemory …" value="">
      <button class="act" id="go">搜索</button></div>
    <div id="hits"></div>
    <h3 style="font-size:14px;margin:18px 0 6px">新增一条</h3>
    <div class="row"><input id="nclaim" type="text" placeholder="claim"><input id="nasof" type="text" placeholder="as_of YYYY-MM-DD" style="width:150px"><input id="nfals" type="text" placeholder="falsified_by"></div>
    <div class="row"><button class="act" id="addbtn">写入</button><span class="muted" id="addmsg"></span></div>
  </section>
  <section id="tab-system"><pre id="sys"></pre></section>
</main>
<script>
const TOKEN="__TOKEN__", READONLY=__READONLY__;
const $=s=>document.querySelector(s);
function esc(s){return String(s==null?"":s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]))}
if(READONLY) $("#ro").style.display="block";
document.querySelectorAll("nav button").forEach(b=>b.addEventListener("click",()=>{
  document.querySelectorAll("nav button").forEach(x=>x.classList.remove("on"));
  document.querySelectorAll("main section").forEach(x=>x.classList.remove("on"));
  b.classList.add("on"); $("#tab-"+b.dataset.tab).classList.add("on");
  if(b.dataset.tab==="graph") loadGraph();
}));
async function jget(p){const r=await fetch(p);return r.json()}
async function jpost(p,body){const r=await fetch(p,{method:"POST",headers:{"Content-Type":"application/json","X-QMemory-Token":TOKEN},body:JSON.stringify(body)});return r.json()}
function nodeTable(rows){
  if(!rows||!rows.length) return '<div class="muted">（无）</div>';
  let h='<table><tr><th>key</th><th>kind</th><th>亮度</th><th>星等</th><th>verdict</th><th>claim</th></tr>';
  for(const n of rows) h+='<tr><td><code>'+esc(n.key)+'</code></td><td>'+esc(n.kind)+'</td><td>'+Number(n.brightness||0).toFixed(2)+'</td><td>'+(n.stars||1)+'</td><td>'+esc(n.verdict)+'</td><td>'+esc((n.claim||n.title||"").slice(0,80))+'</td></tr>';
  return h+'</table>';
}
async function loadOverview(){
  const d=await jget("/api/overview");
  $("#db").textContent=d.db; $("#ver").textContent="v"+d.version;
  const c=d.counts;
  $("#cards").innerHTML=[["节点",c.nodes],["边",c.edges],["采用",c.uses],["断言",c.asserts],["候选",c.candidates],["审计发现",c.findings],["到期断言",d.due],["健康度",d.health==null?"—":Number(d.health).toFixed(2)]]
    .map(x=>'<div class="card"><b>'+esc(x[1])+'</b><span>'+x[0]+'</span></div>').join("");
  $("#top").innerHTML=nodeTable(d.top.map(n=>Object.assign({claim:n.title||n.key},n)));
  $("#uses").innerHTML=(d.recent_uses||[]).map(u=>'<div class="muted">'+esc(u.used_at)+' · '+esc(u.key)+' · '+esc(u.outcome)+'</div>').join("")||'<div class="muted">（无）</div>';
}
let G=null;
function layout(nodes,edges){
  const W=900,H=460,cx=W/2,cy=H/2;
  nodes.forEach((n,i)=>{const a=i/Math.max(1,nodes.length)*Math.PI*2;n.x=cx+220*Math.cos(a);n.y=cy+170*Math.sin(a);n.vx=0;n.vy=0});
  const byKey=new Map(nodes.map(n=>[n.key,n]));
  for(let it=0;it<60 && nodes.length<=150;it++){
    for(let i=0;i<nodes.length;i++)for(let j=i+1;j<nodes.length;j++){const a=nodes[i],b=nodes[j];let dx=a.x-b.x,dy=a.y-b.y;let d2=dx*dx+dy*dy+0.01;const f=Math.min(2000/d2,2);dx/=Math.sqrt(d2);dy/=Math.sqrt(d2);a.vx+=dx*f;a.vy+=dy*f;b.vx-=dx*f;b.vy-=dy*f}
    for(const e of edges){const a=byKey.get(e.a),b=byKey.get(e.b);if(!a||!b)continue;let dx=b.x-a.x,dy=b.y-a.y;const d=Math.sqrt(dx*dx+dy*dy)+0.01;const f=(d-100)*0.01;dx/=d;dy/=d;a.vx+=dx*f;a.vy+=dy*f;b.vx-=dx*f;b.vy-=dy*f}
    for(const n of nodes){n.vx+=(cx-n.x)*0.002;n.vy+=(cy-n.y)*0.002;n.vx*=0.85;n.vy*=0.85;n.x=Math.max(20,Math.min(W-20,n.x+n.vx));n.y=Math.max(20,Math.min(H-20,n.y+n.vy))}
  }
}
const KC={judgment:"#4a7bff",fact:"#12a594",entity:"#8b5cf6",opinion:"#d97706",question:"#e0533d"};
const EC={semantic:"#4a7bff",tension:"#e0533d",pending:"#d9a400",cooccur:"#b8c0cc"};
async function loadGraph(){
  if(G){draw(G);return}
  const d=await jget("/api/graph"); G=d;
  layout(d.nodes,d.edges.map(e=>e)); draw(d);
}
function draw(d){
  const byKey=new Map(d.nodes.map(n=>[n.key,n])); let s="";
  for(const e of d.edges){const a=byKey.get(e.a),b=byKey.get(e.b);if(!a||!b)continue;
    s+='<line x1="'+a.x.toFixed(0)+'" y1="'+a.y.toFixed(0)+'" x2="'+b.x.toFixed(0)+'" y2="'+b.y.toFixed(0)+'" stroke="'+(EC[e.kind4]||"#94a3b8")+'" stroke-width="'+(0.6+Math.min(3,(e.weight||0)*2)).toFixed(1)+'" stroke-opacity="0.5"/>';}
  for(const n of d.nodes){const r=4+12*(n.brightness||0); s+='<g class="nd" data-key="'+esc(n.key)+'"><circle cx="'+n.x.toFixed(0)+'" cy="'+n.y.toFixed(0)+'" r="'+r.toFixed(1)+'" fill="'+(KC[n.kind]||"#64748b")+'" fill-opacity="'+(n.stage==="active"?0.85:0.35)+'"><title>'+esc(n.key)+'</title></circle></g>';}
  $("#map").innerHTML=s;
  document.querySelectorAll(".nd").forEach(g=>g.addEventListener("click",()=>showNode(g.dataset.key)));
}
async function showNode(key){
  const d=await jget("/api/node?key="+encodeURIComponent(key)); const n=d.node;
  $("#nodebox").innerHTML='<div class="card"><b>'+esc(n.key)+'</b><div>'+esc(n.claim)+'</div><div class="muted">kind '+esc(n.kind)+' · stage '+esc(n.stage)+' · verdict '+esc(n.verdict)+' · as_of '+esc(n.as_of||"—")+' · falsified_by '+esc(n.falsified_by||"—")+' · 亮度 '+Number(n.brightness||0).toFixed(2)+' · hits '+n.hits+'/shown '+n.shown+'</div><div class="muted">边 '+((d.edges||[]).length)+' 条</div></div>';
}
async function doSearch(){
  const q=$("#q").value.trim(); if(!q) return;
  const rows=await jget("/api/search?q="+encodeURIComponent(q)+"&k=8");
  $("#hits").innerHTML=nodeTable(rows);
}
$("#go").onclick=doSearch; $("#q").addEventListener("keydown",e=>{if(e.key==="Enter")doSearch()});
$("#addbtn").onclick=async()=>{
  const r=await jpost("/api/add",{claim:$("#nclaim").value,as_of:$("#nasof").value,falsified_by:$("#nfals").value});
  $("#addmsg").textContent=r.ok?("✅ 已写入 "+r.key):("❌ "+(r.error||""));
  if(r.ok) loadOverview();
};
(async()=>{await loadOverview(); const s=await jget("/api/system"); $("#sys").textContent=JSON.stringify(s,null,2);})();
</script></body></html>
"""
