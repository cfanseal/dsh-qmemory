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

from . import (__version__, archive, audit, config, console_ui, feedback, graph, impact,
               ledger_ui, recall, review, revise, score, scopes, trail, verify)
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

    def _discard_body(self, limit: int = 1_000_000) -> None:
        """在提前返回 403 前读掉小请求体，避免 Windows 客户端收到 TCP RST。"""
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except (TypeError, ValueError):
            return
        if n <= 0 or n > limit:
            return
        try:
            self.rfile.read(n)
        except OSError:
            pass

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

    def _st_project(self, pid: str, readonly: bool = True):
        """只允许打开注册表里的本机项目，拒绝任意路径。"""
        info = scopes.find_project(str(pid or "").strip())
        if info is None or not info.get("exists"):
            return None
        try:
            st = Store(info["db_path"], readonly=readonly)
        except Exception:  # noqa: BLE001
            return None
        try:
            scopes.touch_project(info["pid"])
        except Exception:  # noqa: BLE001
            pass
        return st

    def _read_store(self, qs, *, readonly: bool = True):
        """project 参数优先（注册项目）；否则按 domain（当前项目/shared/profile/harness）。"""
        project = (qs.get("project") or [""])[0].strip()
        dom = (qs.get("domain") or [""])[0].strip()
        if project:
            return self._st_project(project, readonly=readonly)
        return self._st_domain(dom, readonly=readonly)

    # ── GET ─────────────────────────────────────────────────
    def do_GET(self):  # noqa: N802
        if not self._host_ok():
            return self._json(403, {"error": "bad host"})
        u = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(u.query)
        if u.path in ("/", "/index.html"):
            html = (console_ui.HTML.replace("__TOKEN__", self.server.qm["token"])  # type: ignore[attr-defined]
                        .replace("__READONLY__", "true" if self.server.qm["readonly"] else "false"))  # type: ignore[attr-defined]
            return self._send(200, html.encode("utf-8"))
        try:
            if u.path == "/api/overview":
                st = self._read_store(qs)
                if st is None:
                    return self._json(404, {"error": "unknown space"})
                try:
                    return self._overview(st)
                finally:
                    st.close()
            if u.path == "/ledger":
                st = self._st()
                try:
                    return self._send(200, ledger_ui.render_html(st).encode("utf-8"))
                finally:
                    st.close()
            if u.path == "/api/graph":
                st = self._read_store(qs)
                if st is None:
                    return self._json(404, {"error": "unknown space"})
                try:
                    lim = int((qs.get("limit") or ["600"])[0] or 600)
                    return self._json(200, graph.star_map(
                        st, max_nodes=(lim if lim > 0 else None)))
                finally:
                    st.close()
            if u.path == "/api/search":
                q = (qs.get("q") or [""])[0]
                k = int((qs.get("k") or ["6"])[0] or 6)
                st = self._read_store(qs)
                if st is None:
                    return self._json(404, {"error": "unknown space"})
                try:
                    # QM-46：只读路径不许 record_shown（写库）
                    return self._json(200, recall.recall(st, q, k=k, record_shown=False))
                finally:
                    st.close()
            if u.path == "/api/node":
                key = (qs.get("key") or [""])[0]
                st = self._read_store(qs)
                if st is None:
                    return self._json(404, {"error": "unknown space"})
                try:
                    n = st.node_get(key)
                    if n is None:
                        return self._json(404, {"error": "no such key"})
                    return self._json(200, self._node_detail(st, key))
                finally:
                    st.close()
            if u.path == "/api/nodes":
                st = self._read_store(qs)
                if st is None:
                    return self._json(404, {"error": "unknown space"})
                try:
                    return self._json(200, self._node_list(st, qs))
                finally:
                    st.close()
            if u.path == "/api/review-queue":
                st = self._read_store(qs)
                if st is None:
                    return self._json(404, {"error": "unknown space"})
                try:
                    return self._json(200, review.review_queue(st))
                finally:
                    st.close()
            if u.path == "/api/metrics":
                st = self._read_store(qs)
                if st is None:
                    return self._json(404, {"error": "unknown space"})
                try:
                    return self._json(200, score.report(st))
                finally:
                    st.close()
            if u.path == "/api/sources":
                st = self._read_store(qs)
                if st is None:
                    return self._json(404, {"error": "unknown space"})
                try:
                    return self._json(200, st.source_list(
                        kind=(qs.get("kind") or [None])[0],
                        grade=(qs.get("grade") or [None])[0],
                        limit=int((qs.get("limit") or ["500"])[0])))
                finally:
                    st.close()
            if u.path == "/api/evidence":
                st = self._read_store(qs)
                if st is None:
                    return self._json(404, {"error": "unknown space"})
                try:
                    sid = (qs.get("source") or [""])[0]
                    return self._json(200, st.evidence_list(
                        node_key=(qs.get("node") or [None])[0],
                        source_id=int(sid) if sid else None,
                        stance=(qs.get("stance") or [None])[0],
                        limit=int((qs.get("limit") or ["500"])[0])))
                finally:
                    st.close()
            if u.path == "/api/outcomes":
                st = self._read_store(qs)
                if st is None:
                    return self._json(404, {"error": "unknown space"})
                try:
                    return self._json(200, st.outcome_list(
                        node_key=(qs.get("node") or [None])[0],
                        horizon=(qs.get("horizon") or [None])[0],
                        limit=int((qs.get("limit") or ["500"])[0])))
                finally:
                    st.close()
            if u.path == "/api/projects":
                return self._json(200, scopes.list_projects())
            if u.path == "/api/spaces":
                return self._json(200, self._spaces())
            if u.path == "/api/system":
                st = self._read_store(qs)
                if st is None:
                    return self._json(404, {"error": "unknown space"})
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

    def _node_detail(self, st: Store, key: str) -> dict:
        n = st.node_get(key)
        imps = [x for x in impact.list_impacts(st, open_only=False)
                if x.get("source_key") == key or x.get("target_key") == key]
        evs = st.evidence_list(node_key=key, limit=100000)
        src: dict[int, dict] = {}
        for e in evs:
            s = st.source_get(e["source_id"])
            if s is not None:
                src[int(s["id"])] = s
        return {
            "node": n,
            "edges": st.edge_list(key=key),
            "asserts": st.assert_list(key=key),
            "reviews": review.review_list(st, key=key),
            "impacts": imps,
            "evidence": evs,
            "sources": list(src.values()),
            "outcomes": st.outcome_list(node_key=key, limit=500),
        }

    def _node_list(self, st: Store, qs) -> list[dict]:
        kind = (qs.get("kind") or [""])[0].strip() or None
        stage = (qs.get("stage") or [""])[0].strip()
        scope = (qs.get("scope") or [""])[0].strip() or None
        q = (qs.get("q") or [""])[0].strip().lower()
        limit = int((qs.get("limit") or ["500"])[0] or 500)
        nodes = st.node_list(kind=kind, scope=scope)
        if stage == "active":
            nodes = [n for n in nodes if n.get("stage") in ("active", "settled")]
        elif stage:
            nodes = [n for n in nodes if n.get("stage") == stage]
        if q:
            nodes = [n for n in nodes if q in " ".join(
                str(n.get(k) or "") for k in
                ("key", "title", "claim", "body", "tags", "trigger", "entities")).lower()]
        nodes.sort(key=lambda n: (-(n.get("brightness") or 0), n["key"]))
        return nodes[:max(1, limit)]

    def _spaces(self) -> list[dict]:
        cur = self._st()
        cur_path = Path(cur.path)
        cur_scope = str(cur.meta_get("scope_kind") or "project")
        try:
            cur_counts = cur.counts()
            cur_health = score.report(cur).get("health")
        finally:
            cur.close()
        out: list[dict] = []
        seen: set[str] = set()
        for p in scopes.list_projects():
            dbp = Path(p["db_path"])
            counts = None
            health = None
            if dbp.exists():
                try:
                    s = Store(str(dbp), readonly=True)
                    try:
                        counts = s.counts()
                        health = score.report(s).get("health")
                    finally:
                        s.close()
                except Exception:  # noqa: BLE001
                    counts = None
            is_cur = dbp.resolve() == cur_path.resolve()
            seen.add(str(dbp.resolve()))
            out.append({
                "key": "project:" + p["pid"], "kind": "project",
                "label": p["title"], "title": p["title"], "project": p["pid"],
                "domain": None, "path": p["db_path"], "exists": bool(p["exists"]),
                "current": is_cur, "scope_kind": "project" if is_cur else "project",
                "counts": counts, "health": health,
            })
        if str(cur_path.resolve()) not in seen:
            out.insert(0, {
                "key": "current", "kind": "project", "label": "当前项目",
                "title": "当前项目", "project": None, "domain": None,
                "path": cur_path.as_posix(), "exists": True, "current": True,
                "scope_kind": cur_scope, "counts": cur_counts, "health": cur_health,
            })
        for it in list_scopes(cur_path):
            if it["kind"] == "project":
                continue
            if Path(it["path"]).resolve() == cur_path.resolve():
                continue
            counts = health = None
            try:
                s2 = Store(it["path"], readonly=True)
                try:
                    counts = s2.counts()
                    health = score.report(s2).get("health")
                finally:
                    s2.close()
            except Exception:  # noqa: BLE001
                pass
            out.append({
                "key": "domain:" + it["kind"], "kind": it["kind"],
                "label": it["kind"], "title": it["kind"], "project": None,
                "domain": it["kind"], "path": str(it["path"]), "exists": True,
                "current": False, "scope_kind": it["kind"],
                "counts": counts, "health": health,
            })
        return out

    def _overview(self, st: Store) -> None:
        rep = score.report(st)
        counts = st.counts()
        due = len(verify.due_assertions(st))
        top = sorted(st.node_list(stage=("active", "settled")),
                     key=lambda n: -(n.get("brightness") or 0))[:8]
        out = {
            "version": __version__, "db": st.path, "counts": counts,
            "health": rep.get("health"), "due": due,
            "scope_kind": st.meta_get("scope_kind"),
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

    # ── POST（写；需 token，且 --read-only 下 403）────────────
    def do_POST(self):  # noqa: N802
        if not self._host_ok():
            self._discard_body()
            return self._json(403, {"error": "bad host"})
        if self.server.qm["readonly"]:  # type: ignore[attr-defined]
            self._discard_body()
            return self._json(403, {"error": "read-only"})
        if not self._auth():
            self._discard_body()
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
        def target():
            project = str(body.get("project") or "").strip()
            dom = str(body.get("domain") or "").strip()
            if project:
                use = self._st_project(project, readonly=False)
                if use is None:
                    raise ValueError("unknown project: %s" % project)
                return use, True, "project"
            if dom and dom != "project":
                use = self._st_domain(dom, readonly=False)
                if use is None:
                    raise ValueError("unknown domain: %s" % dom)
                return use, True, dom
            return st, False, "project"

        if path == "/api/add":
            use, own, scope_val = target()
            try:
                scope_val = str(body.get("scope") or scope_val)
                r = revise.remember(
                    use, body.get("claim") or "", key=body.get("key"), trigger=body.get("trigger"),
                    as_of=body.get("as_of"), falsified_by=body.get("falsified_by"),
                    scope=scope_val, allow_missing=bool(body.get("allow_missing")))
                graph.refresh(use)
                trail.append(use.path, "admin.add", key=r["node"]["key"])
                return self._json(200, {"ok": True, "key": r["node"]["key"],
                                        "domain": scope_val,
                                        "conflicts": r["conflicts"]})
            finally:
                if own:
                    use.close()
        if path == "/api/use":
            use, own, _scope = target()
            try:
                r = feedback.use(use, body.get("key") or "", body.get("outcome") or "accepted")
                graph.refresh(use)
                trail.append(use.path, "admin.use", key=body.get("key"),
                             outcome=body.get("outcome") or "accepted")
                return self._json(200, {"ok": True, "use": r})
            finally:
                if own:
                    use.close()
        if path == "/api/revise":
            use, own, _scope = target()
            try:
                r = revise.revise(use, body.get("key") or "", note=body.get("note") or "",
                                  new_claim=body.get("new_claim"))
                graph.refresh(use)
                trail.append(use.path, "admin.revise", key=body.get("key"),
                             new_key=r.get("new_key"))
                return self._json(200, {"ok": True, "result": r})
            finally:
                if own:
                    use.close()
        if path == "/api/assert/judge":
            use, own, _scope = target()
            try:
                r = verify.judge_assertion(use, int(body.get("id") or 0),
                                           body.get("status") or "true",
                                           note=body.get("note") or "")
                graph.refresh(use)
                trail.append(use.path, "admin.assert.judge", id=body.get("id"),
                             status=body.get("status"))
                return self._json(200, {"ok": True, "assert": r})
            finally:
                if own:
                    use.close()
        if path == "/api/audit/run":
            use, own, _scope = target()
            try:
                r = audit.run(use)
                return self._json(200, {"ok": True, "total": r["total"],
                                        "by_level": r["by_level"]})
            finally:
                if own:
                    use.close()
        if path == "/api/review":
            use, own, _scope = target()
            try:
                aid = int(body.get("assert_id") or 0) or None
                conf = body.get("confidence_after")
                r = review.apply_review(
                    use, body.get("key") or "", body.get("decision") or "",
                    evidence=body.get("evidence") or "", assert_id=aid,
                    due_after=body.get("due_after") or None,
                    note=body.get("note") or "", actor=body.get("actor") or "user",
                    requested_by=body.get("requested_by") or "user",
                    request_id=body.get("request_id") or None,
                    confidence_after=(float(conf) if conf not in (None, "") else None))
                trail.append(use.path, "admin.review", key=body.get("key"),
                             decision=body.get("decision"))
                return self._json(200, {"ok": True, "review": r})
            finally:
                if own:
                    use.close()
        if path in ("/api/archive", "/api/delete", "/api/restore"):
            use, own, _scope = target()
            try:
                key = body.get("key") or ""
                if path == "/api/archive":
                    r = archive.archive(use, key, reason=body.get("reason") or "")
                    action = "admin.archive"
                elif path == "/api/delete":
                    r = archive.soft_delete(use, key, reason=body.get("reason") or "")
                    action = "admin.delete"
                else:
                    r = archive.restore(use, key)
                    action = "admin.restore"
                trail.append(use.path, action, key=key)
                return self._json(200, {"ok": True, "node": r})
            finally:
                if own:
                    use.close()
        if path == "/api/promote":
            use, own, _scope = target()
            try:
                r = scopes.promote(use, body.get("key") or "", body.get("to") or "shared")
                trail.append(use.path, "admin.promote", key=body.get("key"),
                             to=body.get("to") or "shared")
                return self._json(200, {"ok": True, **r})
            finally:
                if own:
                    use.close()
        if path == "/api/source/add":
            use, own, _scope = target()
            try:
                sid, created = use.source_add(
                    title=body.get("title") or "", kind=body.get("kind"),
                    publisher=body.get("publisher"), url=body.get("url"),
                    published_at=body.get("published_at"), grade=body.get("grade"),
                    tags=body.get("tags"), content=body.get("content"))
                trail.append(use.path, "admin.source.add", id=sid,
                             title=body.get("title") or "")
                return self._json(200, {"ok": True, "id": sid, "created": created,
                                        "source": use.source_get(sid)})
            finally:
                if own:
                    use.close()
        if path == "/api/evidence/add":
            use, own, _scope = target()
            try:
                eid, created = use.evidence_add(
                    body.get("node") or "", int(body.get("source") or 0),
                    stance=body.get("stance") or "supports",
                    quote=body.get("quote") or "", locator=body.get("locator"),
                    weight=body.get("weight"), note=body.get("note"))
                trail.append(use.path, "admin.evidence.add", id=eid,
                             node=body.get("node"))
                return self._json(200, {"ok": True, "id": eid, "created": created,
                                        "evidence": use.evidence_get(eid)})
            finally:
                if own:
                    use.close()
        if path == "/api/outcome/add":
            use, own, _scope = target()
            try:
                oid, created = use.outcome_add(
                    body.get("node") or "", outcome=body.get("outcome") or "",
                    horizon=body.get("horizon") or "1Y",
                    evaluated_at=body.get("evaluated_at") or None,
                    return_pct=body.get("return_pct"),
                    benchmark_return_pct=body.get("benchmark_return_pct"),
                    alpha_pct=body.get("alpha_pct"),
                    max_drawdown_pct=body.get("max_drawdown_pct"),
                    catalyst_hit=body.get("catalyst_hit"),
                    note=body.get("note") or "", source_id=body.get("source_id"))
                trail.append(use.path, "admin.outcome.add", id=oid,
                             node=body.get("node"), outcome=body.get("outcome"))
                return self._json(200, {"ok": True, "id": oid, "created": created,
                                        "outcome": use.outcome_get(oid)})
            finally:
                if own:
                    use.close()
        if path == "/api/projects/add":
            r = scopes.register_project(
                body.get("path") or os.getcwd(), title=body.get("title") or None)
            return self._json(200, {"ok": True, "project": r})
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
            # mypy 在 Linux runner 上看不到 Windows-only 的 ctypes.windll。
            windll = getattr(ctypes, "windll")
            kernel32 = windll.kernel32
            h = kernel32.OpenProcess(0x1000, False, int(pid))
            if not h:
                return False
            kernel32.CloseHandle(h)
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


def _detach_launch(db_path, host: str, port: int, readonly: bool, token: str | None,
                   stop_hint: str = "qmemory serve --stop") -> int:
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
    print("   日志：%s ｜ 停止：%s" % (_logfile(db_path), stop_hint))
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
          detach: bool = False, stop: bool = False, scope_list=None,
          stop_hint: str | None = None) -> int:
    if stop:
        return _detach_stop(db_path)
    if detach:
        return _detach_launch(db_path, host, port, readonly, token,
                              stop_hint=stop_hint or "qmemory serve --stop")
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
