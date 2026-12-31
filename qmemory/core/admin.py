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

from . import (__version__, audit, config, feedback, graph, ledger_ui, recall,
               revise, score, trail, verify)
from .store import SchemaUpgradeRequired, Store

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

    def _st_domain(self, kind: str, readonly: bool = True):
        """按域 kind 打开对应库（project → 主库；shared/profile/harness:<id> → 用户级）。"""
        k = (kind or "").strip()
        if not k or k == "project":
            return self._st(readonly=readonly)
        for it in list_scopes(self.server.qm["db"]):  # type: ignore[attr-defined]
            if it["kind"] == k:
                return Store(it["path"], readonly=readonly)
        return None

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
            if u.path == "/ledger":
                st = self._st()
                try:
                    return self._send(200, ledger_ui.render_html(st).encode("utf-8"))
                finally:
                    st.close()
            if u.path == "/api/graph":
                dom = (qs.get("domain") or [""])[0]
                st = self._st_domain(dom)
                if st is None:
                    return self._json(404, {"error": "unknown domain: %s" % dom})
                try:
                    return self._json(200, graph.star_map(st))
                finally:
                    st.close()
            if u.path == "/api/search":
                q = (qs.get("q") or [""])[0]
                k = int((qs.get("k") or ["6"])[0] or 6)
                dom = (qs.get("domain") or [""])[0]
                st = self._st_domain(dom)
                if st is None:
                    return self._json(404, {"error": "unknown domain: %s" % dom})
                try:
                    # QM-46：只读路径不许 record_shown（写库）
                    return self._json(200, recall.recall(st, q, k=k, record_shown=False))
                finally:
                    st.close()
            if u.path == "/api/node":
                key = (qs.get("key") or [""])[0]
                dom = (qs.get("domain") or [""])[0]
                st = self._st_domain(dom)
                if st is None:
                    return self._json(404, {"error": "unknown domain: %s" % dom})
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
        except SchemaUpgradeRequired as e:
            return self._json(409, {"error": str(e), "code": "schema_upgrade_required"})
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
            sl = self.server.qm.get("scopes")  # type: ignore[attr-defined]
            if sl:
                # 用 list_scopes 现场发现（含 harness/*.db），不止启动时 resolve 的那几个
                sc_out = []
                for it in list_scopes(st.path):
                    try:
                        s2 = Store(it["path"], readonly=True)
                        try:
                            sc_out.append({
                                "kind": it["kind"], "path": str(it["path"]),
                                "counts": s2.counts(),
                                "health": score.report(s2).get("health"),
                            })
                        finally:
                            s2.close()
                    except Exception:  # noqa: BLE001
                        continue
                out["scopes"] = sc_out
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
            dom = (body.get("domain") or "").strip()
            use = st
            scope_val = body.get("scope") or "project"
            if dom and dom != "project":
                s2 = self._st_domain(dom, readonly=False)
                if s2 is None:
                    return self._json(400, {"error": "unknown domain: %s" % dom})
                use = s2
                scope_val = dom
            try:
                r = revise.remember(
                    use, body.get("claim") or "", key=body.get("key"), trigger=body.get("trigger"),
                    as_of=body.get("as_of"), falsified_by=body.get("falsified_by"),
                    scope=scope_val, allow_missing=bool(body.get("allow_missing")))
                graph.refresh(use)
                trail.append(use.path, "admin.add", key=r["node"]["key"])
                return self._json(200, {"ok": True, "key": r["node"]["key"],
                                        "domain": dom or "project",
                                        "conflicts": r["conflicts"]})
            finally:
                if use is not st:
                    use.close()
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
                readonly: bool = False, token: str | None = None,
                scope_list=None):
    """建服务（不 serve）：返回 (srv, token)。测试里用它 bind 0 端口。"""
    token = _token_from(token)
    if port:
        port = _pick_port(host, int(port))
    srv = _Server((host, 0 if not port else port), Handler)
    actual = srv.server_address[1]
    hosts = {"127.0.0.1", "localhost", "::1", "[::1]"}
    if host not in ("127.0.0.1", "localhost", "::1"):
        hosts.add(host)
    srv.qm = {"db": str(db_path), "token": token, "readonly": bool(readonly),  # type: ignore[attr-defined]
              "hosts": hosts, "port": actual, "host": host,
              "scopes": list(scope_list) if scope_list else None}
    return srv, token


def list_scopes(db_path) -> list[dict]:
    """本机可见的域：project（当前库）+ ~/.qmemory/{shared,profile}.db + harness/*.db。"""
    out = [{"kind": "project", "path": str(db_path)}]
    home = config.home_dir()
    for kind in ("shared", "profile"):
        p = home / ("%s.db" % kind)
        if p.exists():
            out.append({"kind": kind, "path": str(p)})
    hd = home / "harness"
    if hd.is_dir():
        for p in sorted(hd.glob("*.db")):
            out.append({"kind": "harness:" + p.stem, "path": str(p)})
    return out


def _pidfile(db_path) -> Path:
    return Path(str(db_path)).parent / "serve.pid"


def _logfile(db_path) -> Path:
    return Path(str(db_path)).parent / "serve.log"


def _pid_alive(pid: int) -> bool:
    """进程是否存在（Windows **不要** 用 os.kill(pid, 0) —— 那会 TerminateProcess）。"""
    if not pid or pid <= 0:
        return False
    try:
        if os.name == "nt":
            import ctypes
            h = ctypes.windll.kernel32.OpenProcess(0x1000, False, int(pid))
            if not h:
                return False
            ctypes.windll.kernel32.CloseHandle(h)
            return True
        os.kill(int(pid), 0)
        return True
    except Exception:  # noqa: BLE001
        return False


def _proc_cmdline(pid: int) -> str | None:
    """取某 pid 的命令行（QM-59：--stop 杀之前先验身份）。"""
    try:
        if os.name == "nt":
            ps = ("Get-CimInstance Win32_Process -Filter 'ProcessId=%d' | "
                  "Select-Object -ExpandProperty CommandLine") % int(pid)
            r = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                               capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=20)
            return (r.stdout or "").strip() or None
        p = Path("/proc/%d/cmdline" % int(pid))
        if p.exists():
            return p.read_text(errors="ignore").replace("\0", " ").strip() or None
    except Exception:  # noqa: BLE001
        pass
    return None


def _ps_quote(s) -> str:
    """PowerShell 单引号字面量（内部 ' → ''）。"""
    return "'" + str(s).replace("'", "''") + "'"


def _detach_launch(db_path, host: str, port: int, readonly: bool, token: str | None) -> int:
    """真正脱离会话的后台进程（不挂 tool 的 background job；不占「运行中」）。

    子进程 detached + 日志写 .qmemory/serve.log + pid 写 .qmemory/serve.pid；
    停：qmemory serve --stop。
    """
    pf = _pidfile(db_path)
    if pf.exists():
        try:
            old = json.loads(pf.read_text(encoding="utf-8"))
            if _pid_alive(int(old.get("pid", 0))):
                print("⚠ 已有一个 serve 在跑（pid=%s，%s）—— 先 `qmemory serve --stop`" % (
                    old.get("pid"), old.get("url")))
                return 1
        except (OSError, ValueError):
            pass          # pid 已死 → 覆盖
    real_port = _pick_port(host, int(port or 8765))
    tok = _token_from(token)
    args = [sys.executable, "-X", "utf8", "-m", "qmemory", "serve",
            "--port", str(real_port), "--host", host, "--db", str(db_path)]
    if readonly:
        args.append("--read-only")
    # QM-58：token 不走命令行（改环境变量透传）
    env = dict(os.environ)
    env["QMEMORY_ADMIN_TOKEN"] = tok
    log = open(_logfile(db_path), "a", encoding="utf-8")
    try:
        if os.name == "nt":
            # QM-58：参数走 PowerShell 单引号数组（' 内 → ''），不再用双引号拼字符串
            ps_args = ",".join(_ps_quote(a) for a in args[1:])
            workdir = os.getcwd()
            ps = ("$env:QMEMORY_ADMIN_TOKEN = %s; $p = Start-Process -FilePath %s "
                  "-ArgumentList @(%s) -WorkingDirectory %s -WindowStyle Hidden "
                  "-PassThru; $p.Id") % (
                _ps_quote(tok), _ps_quote(sys.executable), ps_args, _ps_quote(workdir))
            r = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                               capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=30)
            pid = 0
            try:
                pid = int((r.stdout or "").strip().splitlines()[-1].strip())
            except Exception:  # noqa: BLE001
                pid = 0
            if not pid:
                flags = (getattr(subprocess, "DETACHED_PROCESS", 0)
                         | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
                p = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT,
                                     stdin=subprocess.DEVNULL, creationflags=flags,
                                     close_fds=True, env=env)
                pid = p.pid
        else:
            p = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT,
                                 stdin=subprocess.DEVNULL, start_new_session=True, env=env)
            pid = p.pid
    finally:
        log.close()
    url = "http://%s:%d/" % ("127.0.0.1" if host in ("0.0.0.0", "::") else host, real_port)
    time.sleep(0.6)
    pf.write_text(json.dumps({"pid": pid, "port": real_port, "host": host,
                              "url": url, "started": time.strftime("%Y-%m-%d %H:%M:%S")},
                             ensure_ascii=False), encoding="utf-8")
    print("✅ 管理台已 detach 启动（不占本会话）：%s  pid=%d" % (url, pid))
    print("   token：%s" % tok)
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
        cmd = _proc_cmdline(pid) or ""
        looks_serve = bool(cmd) and ("qmemory" in cmd.lower()) and ("serve" in cmd.lower())
        if not looks_serve:
            print("pid %d 看起来不是 qmemory serve（命令行：%s）→ 不杀" % (
                pid, (cmd or "?")[:120]))
        else:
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
          detach: bool = False, stop: bool = False, scope_list=None) -> int:
    if stop:
        return _detach_stop(db_path)
    if detach:
        return _detach_launch(db_path, host, port, readonly, token)
    if host not in ("127.0.0.1", "localhost", "::1"):
        print("⚠ 绑定到非 loopback（%s）—— 请确认网络环境可信" % host)
    try:
        probe = Store(db_path, readonly=readonly)
        probe.close()
    except SchemaUpgradeRequired as e:
        print("⚠ %s" % e)
    except Exception:  # noqa: BLE001
        pass
    srv, tok = make_server(db_path, host, port, readonly=readonly, token=token,
                           scope_list=scope_list)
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
nav a{border:1px solid var(--line);background:#fff;padding:6px 14px;border-radius:999px;font-size:13px;color:var(--brand);text-decoration:none}
main{padding:18px 20px;max-width:1200px;margin:0 auto}
section{display:none} section.on{display:block}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.card b{display:block;font-size:22px} .card span{font-size:12px;color:var(--muted)}
table{width:100%;border-collapse:collapse;font-size:13px;background:var(--card)}
th,td{text-align:left;padding:7px 10px;border-bottom:1px solid var(--line)}
th{color:var(--muted);font-weight:600}
input[type=text]{padding:7px 10px;border:1px solid var(--line);border-radius:8px;font-size:14px;width:min(420px,100%)}
select{border:1px solid var(--line);border-radius:8px;padding:5px 8px;font-size:12px;background:#fff;color:var(--ink)}
button.act{border:1px solid var(--line);background:#fff;border-radius:8px;padding:5px 10px;cursor:pointer;font-size:12px}
button.act:hover{border-color:var(--brand);color:var(--brand)}
.gwrap{position:relative;width:100%;height:540px;background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden;cursor:grab;touch-action:none}
.gwrap.drag{cursor:grabbing}
#gcanvas{width:100%;height:100%;display:block}
.gtip{position:absolute;pointer-events:none;background:rgba(30,41,59,.92);color:#fff;font-size:11px;padding:3px 7px;border-radius:6px;display:none;white-space:nowrap;max-width:360px;overflow:hidden;text-overflow:ellipsis;z-index:5}
.gctl{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:8px}
.gctl select{border:1px solid var(--line);border-radius:8px;padding:5px 8px;font-size:12px;background:#fff;color:var(--ink)}
.gctl input[type=text]{width:180px;font-size:12px;padding:5px 8px}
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
  <button data-tab="domains">多域</button>
  <button data-tab="system">系统</button>
  <a href="/ledger" target="_blank" rel="noopener">判断台账 ↗</a>
</nav>
<main>
  <section id="tab-overview" class="on">
    <div class="cards" id="cards"></div>
    <h3 style="font-size:14px;margin:18px 0 6px">最亮节点</h3><div id="top"></div>
    <h3 style="font-size:14px;margin:18px 0 6px">最近采用</h3><div id="uses"></div>
  </section>
  <section id="tab-graph">
    <div class="gctl">
      <select id="f-domain" title="切换域"><option value="project">project</option></select>
      <select id="f-kind"><option value="">全部 kind</option><option>judgment</option><option>fact</option><option>entity</option><option>opinion</option><option>question</option></select>
      <select id="f-scope"><option value="">全部 scope</option></select>
      <select id="f-stage"><option value="active">active+settled</option><option value="">全部 stage</option></select>
      <input id="g-search" type="text" placeholder="高亮 key / claim …">
      <button class="act" id="g-zoom-in">＋</button>
      <button class="act" id="g-zoom-out">－</button>
      <button class="act" id="g-fit">适配</button>
      <button class="act" id="g-reheat">重排</button>
      <span class="muted" id="g-info"></span>
    </div>
    <div class="gwrap" id="gwrap"><canvas id="gcanvas"></canvas><div class="gtip" id="gtip"></div></div>
    <div class="legend">拖节点 / 滚轮缩放 / 拖空白平移 · 悬停高亮邻居 · 点节点看详情 · 大小=亮度 · 颜色=kind · 边色：语义蓝 / 张力红 / 待解黄 / 共现灰</div>
    <div id="nodebox" style="margin-top:10px"></div>
  </section>
  <section id="tab-search">
    <div class="row"><select id="s-domain"><option value="">project（当前库）</option></select><input id="q" type="text" placeholder="检索 qMemory …" value="">
      <button class="act" id="go">搜索</button></div>
    <div id="hits"></div>
    <h3 style="font-size:14px;margin:18px 0 6px">新增一条</h3>
    <div class="row"><input id="nclaim" type="text" placeholder="claim"><input id="nasof" type="text" placeholder="as_of YYYY-MM-DD" style="width:150px"><input id="nfals" type="text" placeholder="falsified_by"></div>
    <div class="row"><button class="act" id="addbtn">写入</button><span class="muted" id="addmsg"></span></div>
  </section>
  <section id="tab-domains">
    <div class="row"><span class="muted">本机可见的域（project / harness / shared / profile）—— 各域独立 SQLite</span></div>
    <div id="domaintable"></div>
    <div class="legend">「看星图」把星图切到该域 · 「检索」把检索切到该域；「新增一条」写入当前检索选中的域</div>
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
  if(b.dataset.tab==="graph") loadGraph(); else if(b.dataset.tab==="domains") loadDomains(); else stopGraphLoop();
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
  if(d.scopes && d.scopes.length){
    const order={project:1,harness:2,shared:3,profile:4};
    d.scopes.slice().sort((a,b)=>(order[a.kind]||9)-(order[b.kind]||9)).forEach(s=>{
      const h=s.health==null?"—":Number(s.health).toFixed(2);
      $("#cards").insertAdjacentHTML("beforeend",'<div class="card" style="border-left:3px solid var(--brand)"><b>'+esc(s.counts.nodes)+'</b><span>'+esc(s.kind)+' · 边 '+esc(s.counts.edges)+' · 健康 '+h+'</span></div>');
    });
  }
  $("#top").innerHTML=nodeTable(d.top.map(n=>Object.assign({claim:n.title||n.key},n)));
  $("#uses").innerHTML=(d.recent_uses||[]).map(u=>'<div class="muted">'+esc(u.used_at)+' · '+esc(u.key)+' · '+esc(u.outcome)+'</div>').join("")||'<div class="muted">（无）</div>';
}
let GDATA=null, GR=null, GV={k:1,tx:0,ty:0,fitted:false}, GAlpha=0, GActive=false, GRaf=0;
let GSel=null, GHover=null, GDrag=null;
let DOMS=[], GDOM="project";
async function loadDomains(){
  const d=await jget("/api/overview");
  DOMS=(d.scopes&&d.scopes.length)?d.scopes:[{kind:"project",path:d.db,counts:d.counts,health:d.health}];
  const fd=gEl("f-domain");
  if(fd && fd.options.length<=1) DOMS.forEach(s=>{const o=document.createElement("option");o.value=s.kind;o.textContent=s.kind;fd.appendChild(o)});
  const sd=gEl("s-domain");
  if(sd && sd.options.length<=1) DOMS.forEach(s=>{const o=document.createElement("option");o.value=(s.kind==="project"?"":s.kind);o.textContent=s.kind;sd.appendChild(o)});
  const box=gEl("domaintable"); if(!box) return;
  let h='<table><thead><tr><th>域</th><th>节点</th><th>边</th><th>健康度</th><th>路径</th><th>操作</th></tr></thead><tbody>';
  for(const s of DOMS){
    const hh=s.health==null?"—":Number(s.health).toFixed(2);
    h+='<tr><td><b>'+esc(s.kind)+'</b></td><td>'+esc(s.counts.nodes)+'</td><td>'+esc(s.counts.edges)+'</td><td>'+hh+'</td><td class="muted">'+esc(s.path||"")+'</td>'
      +'<td><button class="act" data-g="'+esc(s.kind)+'">看星图</button> <button class="act" data-s="'+esc(s.kind)+'">检索</button></td></tr>';
  }
  box.innerHTML=h+'</tbody></table>';
  box.querySelectorAll("[data-g]").forEach(b=>b.onclick=()=>{setGDomain(b.dataset.g); document.querySelector('nav button[data-tab="graph"]').click();});
  box.querySelectorAll("[data-s]").forEach(b=>b.onclick=()=>{
    const sd2=gEl("s-domain"); if(sd2) sd2.value=(b.dataset.s==="project"?"":b.dataset.s);
    document.querySelector('nav button[data-tab="search"]').click();
    const q=gEl("q"); if(q) q.focus();
  });
}
function setGDomain(kind){
  GDOM=kind||"project";
  const fd=gEl("f-domain"); if(fd) fd.value=GDOM;
  const fs=gEl("f-scope"); if(fs) fs.innerHTML='<option value="">全部 scope</option>';
  GDATA=null; GR=null; GSel=null; GHover=null; GV.fitted=false;
  if(gEl("tab-graph").classList.contains("on")) loadGraph();
}
const KC={judgment:"#4a7bff",fact:"#12a594",entity:"#8b5cf6",opinion:"#d97706",question:"#e0533d"};
const EC={semantic:"#4a7bff",tension:"#e0533d",pending:"#d9a400",cooccur:"#b8c0cc"};
function gEl(id){return document.getElementById(id)}
function gsize(){const c=gEl("gcanvas");const r=c.getBoundingClientRect();return {w:r.width||900,h:r.height||540}}
function gresize(){const c=gEl("gcanvas");const dpr=window.devicePixelRatio||1;const s=gsize();if(c.width!==Math.round(s.w*dpr)||c.height!==Math.round(s.h*dpr)){c.width=Math.round(s.w*dpr);c.height=Math.round(s.h*dpr);}return {w:s.w,h:s.h,dpr:dpr}}
function updateInfo(){const el=gEl("g-info");if(!el||!GR)return;el.textContent="节点 "+GR.nodes.length+" · 边 "+GR.edges.length+" · 缩放 "+GV.k.toFixed(2)+"×"}
function populateFilters(){
  const scopes=[...new Set(GDATA.nodes.map(n=>n.scope||"default"))].sort();
  const sel=gEl("f-scope");
  if(sel&&sel.options.length<=1){scopes.forEach(s=>{const o=document.createElement("option");o.value=s;o.textContent=s;sel.appendChild(o)})}
}
function fitGraph(){
  if(!GR||!GR.nodes.length)return;
  const s=gsize();
  const xs=GR.nodes.map(n=>n.x),ys=GR.nodes.map(n=>n.y);
  const minx=Math.min.apply(null,xs),maxx=Math.max.apply(null,xs),miny=Math.min.apply(null,ys),maxy=Math.max.apply(null,ys);
  const w=Math.max(80,maxx-minx),h=Math.max(80,maxy-miny);
  GV.k=Math.max(0.25,Math.min(2,Math.min((s.w-90)/w,(s.h-90)/h)));
  GV.tx=s.w/2-(minx+maxx)/2*GV.k; GV.ty=s.h/2-(miny+maxy)/2*GV.k; GV.fitted=true;
  updateInfo();
}
function applyFilters(){
  if(!GDATA)return;
  const fk=(gEl("f-kind")||{}).value||"", fs=(gEl("f-scope")||{}).value||"", fst=(gEl("f-stage")||{}).value;
  const old=new Map((GR?GR.nodes:[]).map(n=>[n.key,n]));
  const nodes=GDATA.nodes.filter(n=>{
    if(fk&&n.kind!==fk)return false;
    if(fs&&(n.scope||"default")!==fs)return false;
    if(fst==="active"&&!(n.stage==="active"||n.stage==="settled"))return false;
    return true;
  });
  const ks=new Set(nodes.map(n=>n.key));
  const edges=GDATA.edges.filter(e=>ks.has(e.a)&&ks.has(e.b));
  nodes.forEach((n,i)=>{
    const o=old.get(n.key);
    if(o&&Number.isFinite(o.x)){n.x=o.x;n.y=o.y;n.vx=o.vx||0;n.vy=o.vy||0}
    else{const a=(i/Math.max(1,nodes.length))*Math.PI*2;n.x=Math.cos(a)*160+(Math.random()-.5)*30;n.y=Math.sin(a)*160+(Math.random()-.5)*30;n.vx=0;n.vy=0}
    n.fx=null;n.fy=null;
  });
  const byKey=new Map(nodes.map(n=>[n.key,n]));
  edges.forEach(e=>{e.s=byKey.get(e.a);e.t=byKey.get(e.b)});
  GR={nodes:nodes,edges:edges};
  GAlpha=0.9;
  if(!GV.fitted)fitGraph();
  updateInfo();render();
}
function stepSim(){
  if(!GR)return;
  const N=GR.nodes,E=GR.edges,n=N.length,a0=GAlpha;
  for(let i=0;i<n;i++){const a=N[i];
    for(let j=i+1;j<n;j++){const b=N[j];let dx=a.x-b.x,dy=a.y-b.y;let d2=dx*dx+dy*dy;if(d2<1)d2=1;if(d2>60000)continue;
      const d=Math.sqrt(d2);const f=Math.min(1800/d2,4)*a0;dx/=d;dy/=d;a.vx+=dx*f;a.vy+=dy*f;b.vx-=dx*f;b.vy-=dy*f}}
  for(const e of E){const a=e.s,b=e.t;let dx=b.x-a.x,dy=b.y-a.y;const d=Math.sqrt(dx*dx+dy*dy)+0.01;const L=90-Math.min(40,(e.weight||0)*30);const f=(d-L)*0.02*a0;dx/=d;dy/=d;a.vx+=dx*f;a.vy+=dy*f;b.vx-=dx*f;b.vy-=dy*f}
  for(const a of N){
    if(a.fx!=null){a.x=a.fx;a.y=a.fy;a.vx=0;a.vy=0;continue}
    a.vx-=a.x*0.0015*a0;a.vy-=a.y*0.0015*a0;
    a.vx*=0.84;a.vy*=0.84;a.x+=a.vx;a.y+=a.vy;
  }
  GAlpha=Math.max(0,a0*0.992-0.0004);
}
function render(){
  if(!GR)return;
  const gz=gresize(),c=gEl("gcanvas"),ctx=c.getContext("2d"),dpr=gz.dpr;
  ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,gz.w,gz.h);
  const focus=GSel||GHover;let fset=null;
  if(focus){fset=new Set([focus]);for(const e of GR.edges){if(e.a===focus)fset.add(e.b);if(e.b===focus)fset.add(e.a)}}
  const q=((gEl("g-search")||{}).value||"").trim().toLowerCase();
  for(const e of GR.edges){
    const hot=focus&&(e.a===focus||e.b===focus);
    ctx.globalAlpha=focus?(hot?0.95:0.06):0.45;
    ctx.strokeStyle=EC[e.kind4]||"#94a3b8";
    ctx.lineWidth=Math.max(0.5,0.6+Math.min(3,(e.weight||0)*2.2));
    ctx.beginPath();ctx.moveTo(e.s.x*GV.k+GV.tx,e.s.y*GV.k+GV.ty);ctx.lineTo(e.t.x*GV.k+GV.tx,e.t.y*GV.k+GV.ty);ctx.stroke();
  }
  for(const n of GR.nodes){
    const sx=n.x*GV.k+GV.tx,sy=n.y*GV.k+GV.ty;
    if(sx<-40||sy<-40||sx>gz.w+40||sy>gz.h+40)continue;
    const r=(3.5+9*(n.brightness||0))*Math.max(0.6,Math.min(2.2,GV.k));
    const dim=fset&&!fset.has(n.key);
    const hit=q&&((n.key||"").toLowerCase().includes(q)||(n.claim||"").toLowerCase().includes(q));
    ctx.globalAlpha=dim?0.12:((n.stage==="active"||n.stage==="settled")?0.95:0.45);
    ctx.fillStyle=hit?"#f59e0b":(KC[n.kind]||"#64748b");
    ctx.beginPath();ctx.arc(sx,sy,r,0,Math.PI*2);ctx.fill();
    if(n.key===GSel){ctx.globalAlpha=1;ctx.lineWidth=2;ctx.strokeStyle="#111827";ctx.stroke()}
  }
  ctx.globalAlpha=1;ctx.font='11px -apple-system,"Segoe UI","Microsoft YaHei",sans-serif';ctx.textBaseline="middle";
  for(const n of GR.nodes){
    if(GV.k<0.5&&n.key!==GSel&&n.key!==GHover)continue;
    if(fset&&!fset.has(n.key))continue;
    const r=(3.5+9*(n.brightness||0))*Math.max(0.6,Math.min(2.2,GV.k));
    const sx=n.x*GV.k+GV.tx+r+4,sy=n.y*GV.k+GV.ty;
    ctx.fillStyle=n.key===GSel?"#111827":"#64748b";
    ctx.fillText(n.key,sx,sy);
  }
}
function pickNode(mx,my){
  if(!GR)return null;let best=null,bd=1e9;
  for(const n of GR.nodes){const sx=n.x*GV.k+GV.tx,sy=n.y*GV.k+GV.ty;const r=(3.5+9*(n.brightness||0))*Math.max(0.6,Math.min(2.2,GV.k))+6;
    const d2=(mx-sx)*(mx-sx)+(my-sy)*(my-sy);if(d2<=r*r&&d2<bd){bd=d2;best=n}}
  return best;
}
function zoomBy(f){
  const s=gsize();const mx=s.w/2,my=s.h/2;
  const k2=Math.max(0.2,Math.min(6,GV.k*f));
  GV.tx=mx-(mx-GV.tx)*(k2/GV.k);GV.ty=my-(my-GV.ty)*(k2/GV.k);GV.k=k2;
  updateInfo();render();
}
function gbind(){
  const c=gEl("gcanvas");if(!c||c.dataset.bound==="1")return;c.dataset.bound="1";
  const xy=e=>{const r=c.getBoundingClientRect();return [e.clientX-r.left,e.clientY-r.top]};
  c.addEventListener("wheel",e=>{e.preventDefault();const m=xy(e);const k2=Math.max(0.2,Math.min(6,GV.k*Math.exp(-e.deltaY*0.0012)));GV.tx=m[0]-(m[0]-GV.tx)*(k2/GV.k);GV.ty=m[1]-(m[1]-GV.ty)*(k2/GV.k);GV.k=k2;updateInfo();render()},{passive:false});
  c.addEventListener("pointerdown",e=>{const m=xy(e);const hit=pickNode(m[0],m[1]);if(hit){GDrag={kind:"node",node:hit,moved:false,ox:m[0],oy:m[1]};hit.fx=hit.x;hit.fy=hit.y}else{GDrag={kind:"pan",moved:false,ox:m[0],oy:m[1],tx:GV.tx,ty:GV.ty}};c.setPointerCapture(e.pointerId);GAlpha=Math.max(GAlpha,0.35)});
  c.addEventListener("pointermove",e=>{const m=xy(e);
    if(GDrag){if(Math.abs(m[0]-GDrag.ox)+Math.abs(m[1]-GDrag.oy)>3)GDrag.moved=true;if(GDrag.kind==="node"){GDrag.node.fx=(m[0]-GV.tx)/GV.k;GDrag.node.fy=(m[1]-GV.ty)/GV.k;GAlpha=Math.max(GAlpha,0.25)}else{GV.tx=GDrag.tx+(m[0]-GDrag.ox);GV.ty=GDrag.ty+(m[1]-GDrag.oy)}render();return}
    const hit=pickNode(m[0],m[1]);const key=hit?hit.key:null;
    if(key!==GHover){GHover=key;render()}
    const tip=gEl("gtip");
    if(tip){if(hit){tip.style.display="block";tip.style.left=(m[0]+14)+"px";tip.style.top=(m[1]+10)+"px";tip.textContent=hit.key+" — "+(hit.claim||hit.title||"")}else{tip.style.display="none"}}
    c.style.cursor=hit?"pointer":"grab";
  });
  const end=()=>{if(!GDrag)return;const d=GDrag;GDrag=null;if(d.kind==="node"){d.node.fx=null;d.node.fy=null;if(!d.moved){GSel=d.node.key;showNode(d.node.key,GDOM)}}render()};
  c.addEventListener("pointerup",end);c.addEventListener("pointercancel",end);
  c.addEventListener("pointerleave",()=>{if(!GDrag){GHover=null;const t=gEl("gtip");if(t)t.style.display="none";render()}});
  ["f-kind","f-scope","f-stage"].forEach(id=>{const el=gEl(id);if(el)el.onchange=()=>applyFilters()});
  const fd=gEl("f-domain"); if(fd) fd.onchange=()=>setGDomain(fd.value);
  const qs=gEl("g-search");if(qs)qs.oninput=()=>render();
  gEl("g-zoom-in").onclick=()=>zoomBy(1.25);
  gEl("g-zoom-out").onclick=()=>zoomBy(0.8);
  gEl("g-fit").onclick=()=>{fitGraph();render()};
  gEl("g-reheat").onclick=()=>{GAlpha=1};
  window.addEventListener("resize",()=>{if(GActive)render()});
}
function gloop(){if(!GActive)return;if(GAlpha>0.01)stepSim();render();GRaf=requestAnimationFrame(gloop)}
function startGraphLoop(){if(GActive)return;GActive=true;GRaf=requestAnimationFrame(gloop)}
function stopGraphLoop(){GActive=false;if(GRaf)cancelAnimationFrame(GRaf)}
async function loadGraph(){
  const fd=gEl("f-domain"); if(fd) GDOM=fd.value||"project";
  if(!GDATA){GDATA=await jget("/api/graph?domain="+encodeURIComponent(GDOM));populateFilters();gbind()}
  if(!GR)applyFilters();else render();
  startGraphLoop();
}
async function showNode(key,dom){
  const qd=(dom && dom!=="project")?"&domain="+encodeURIComponent(dom):"";
  const d=await jget("/api/node?key="+encodeURIComponent(key)+qd); const n=d.node;
  $("#nodebox").innerHTML='<div class="card"><b>'+esc(n.key)+'</b><div>'+esc(n.claim)+'</div><div class="muted">kind '+esc(n.kind)+' · stage '+esc(n.stage)+' · verdict '+esc(n.verdict)+' · as_of '+esc(n.as_of||"—")+' · falsified_by '+esc(n.falsified_by||"—")+' · 亮度 '+Number(n.brightness||0).toFixed(2)+' · hits '+n.hits+'/shown '+n.shown+'</div><div class="muted">边 '+((d.edges||[]).length)+' 条</div></div>';
}
async function doSearch(){
  const q=$("#q").value.trim(); if(!q) return;
  const sd=gEl("s-domain"); const dom=sd?sd.value:"";
  const rows=await jget("/api/search?q="+encodeURIComponent(q)+"&k=8"+(dom?"&domain="+encodeURIComponent(dom):""));
  $("#hits").innerHTML=nodeTable(rows);
}
$("#go").onclick=doSearch; $("#q").addEventListener("keydown",e=>{if(e.key==="Enter")doSearch()});
$("#addbtn").onclick=async()=>{
  const sd=gEl("s-domain"); const dom=sd?sd.value:"";
  const r=await jpost("/api/add",{claim:$("#nclaim").value,as_of:$("#nasof").value,falsified_by:$("#nfals").value,domain:dom});
  $("#addmsg").textContent=r.ok?("✅ 已写入 "+r.key+(r.domain&&r.domain!=="project"?"（"+r.domain+"）":"")):("❌ "+(r.error||""));
  if(r.ok){ loadOverview(); loadDomains(); }
};
(async()=>{await loadOverview(); await loadDomains(); const s=await jget("/api/system"); $("#sys").textContent=JSON.stringify(s,null,2);})();
</script></body></html>
"""
