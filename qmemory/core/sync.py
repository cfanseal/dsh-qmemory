# -*- coding: utf-8 -*-
"""最小在线同步（0.9）：HTTP 传输 bundle，默认只绑 127.0.0.1，Bearer token。

边界：
- 这是“单文件 bundle 的拉/推 + SHA-256 校验”，不是 CRDT；
- 同一 namespace 的冲突是服务端最后 push 覆盖（LWW），pull 到非空本地库必须
 显式 --merge；没有自动冲突合并；
- 不提供 HTTPS/TLS；跨机部署应置于可信 LAN/VPN 或 SSH 隧道之后。
"""
from __future__ import annotations

import hmac
import json
import os
import re
import ssl
import threading
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import __version__, bundle
from .util import now_iso

NAME_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
MAX_BODY = 64 * 1024 * 1024
_LOCK = threading.Lock()


def _token_from(token: str | None) -> str:
    t = (token or os.environ.get("QMEMORY_SYNC_TOKEN") or "").strip()
    if not t:
        raise ValueError("同步需要 token（--token 或 QMEMORY_SYNC_TOKEN）")
    return t


class _Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = (os.name != "nt")


class Handler(BaseHTTPRequestHandler):
    server_version = "qmemory-sync/" + __version__
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):  # noqa: A003
        pass

    def _json(self, code: int, obj) -> None:
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(body)
        except OSError:
            pass

    def _auth(self) -> bool:
        got = (self.headers.get("Authorization") or "").strip()
        want = "Bearer " + self.server.qm["token"]  # type: ignore[attr-defined]
        return hmac.compare_digest(got, want)

    def _name(self) -> str:
        p = urllib.parse.urlparse(self.path).path
        m = re.match(r"^/v1/bundle/([^/]+)$", p)
        if not m:
            raise ValueError("bad path")
        name = urllib.parse.unquote(m.group(1))
        if not NAME_RE.match(name):
            raise ValueError("bad name")
        return name

    def _file(self, name: str) -> Path:
        return Path(self.server.qm["data_dir"]) / (name + ".json")  # type: ignore[attr-defined]

    def do_GET(self):  # noqa: N802
        try:
            if self.path == "/v1/health":
                return self._json(200, {"ok": True, "service": "qmemory-sync",
                                        "version": __version__})
            if not self._auth():
                return self._json(401, {"ok": False, "error": "unauthorized"})
            name = self._name()
            f = self._file(name)
            if not f.exists():
                return self._json(404, {"ok": False, "error": "not found"})
            return self._json(200, json.loads(f.read_text(encoding="utf-8")))
        except ValueError as e:
            return self._json(400, {"ok": False, "error": str(e)})
        except Exception as e:  # noqa: BLE001
            return self._json(500, {"ok": False, "error": str(e)[:300]})

    def do_PUT(self):  # noqa: N802
        if not self._auth():
            return self._json(401, {"ok": False, "error": "unauthorized"})
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n <= 0 or n > MAX_BODY:
                return self._json(413, {"ok": False, "error": "body too large or empty"})
            obj = json.loads(self.rfile.read(n).decode("utf-8"))
            bundle.verify_bundle(obj)
            name = self._name()
            with _LOCK:
                f = self._file(name)
                existing = None
                if f.exists():
                    try:
                        existing = json.loads(f.read_text(encoding="utf-8")).get("sha256")
                    except Exception:  # noqa: BLE001
                        existing = None
                if_none = (self.headers.get("If-None-Match") or "").strip()
                if_match = (self.headers.get("If-Match") or "").strip().strip('"')
                if existing is not None and if_none == "*":
                    return self._json(409, {"ok": False, "error": "conflict: target already exists"})
                if existing is not None and if_match and if_match != "*" and if_match != existing:
                    return self._json(409, {"ok": False, "error": "conflict: remote changed",
                                            "remote_sha256": existing})
                if existing is None and if_match and if_match != "*":
                    return self._json(409, {"ok": False, "error": "conflict: target missing"})
                f.parent.mkdir(parents=True, exist_ok=True)
                tmp = f.with_suffix(".tmp")
                tmp.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8", newline="\n")
                os.replace(tmp, f)
            return self._json(200, {"ok": True, "sha256": obj.get("sha256"),
                                    "name": name, "saved_at": now_iso()})
        except ValueError as e:
            return self._json(400, {"ok": False, "error": str(e)})
        except Exception as e:  # noqa: BLE001
            return self._json(500, {"ok": False, "error": str(e)[:300]})


def make_server(data_dir, host: str = "127.0.0.1", port: int = 8790,
                token: str | None = None, tls_cert: str | None = None,
                tls_key: str | None = None):
    tok = _token_from(token)
    Path(data_dir).mkdir(parents=True, exist_ok=True)
    srv = _Server((host, int(port)), Handler)
    srv.qm = {"token": tok, "data_dir": str(data_dir),  # type: ignore[attr-defined]
              "host": host, "port": srv.server_address[1]}
    if tls_cert or tls_key:
        if not (tls_cert and tls_key):
            srv.server_close()
            raise ValueError("TLS 需要同时提供 cert 与 key")
        try:
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(certfile=tls_cert, keyfile=tls_key)
            srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
        except Exception:
            srv.server_close()
            raise
        srv.qm["tls"] = True  # type: ignore[attr-defined]
    return srv


def serve(data_dir, host: str = "127.0.0.1", port: int = 8790,
          token: str | None = None, tls_cert: str | None = None,
          tls_key: str | None = None) -> int:
    srv = make_server(data_dir, host=host, port=port, token=token,
                      tls_cert=tls_cert, tls_key=tls_key)
    actual = srv.server_address[1]
    scheme = "https" if tls_cert else "http"
    print("qMemory sync：%s://%s:%d/v1/bundle/<name>" % (scheme, host, actual))
    print("  data_dir：%s" % data_dir)
    try:
        import webbrowser  # noqa: F401
    except Exception:  # noqa: BLE001
        pass
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


def _url(base: str, name: str) -> str:
    return base.rstrip("/") + "/v1/bundle/" + urllib.parse.quote(name, safe="")


def _base_url(url: str) -> str:
    return url.rstrip("/").rsplit("/v1/bundle/", 1)[0]


def _request(url: str, token: str, *, method: str = "GET", obj=None,
             timeout: float = 15.0, cafile: str | None = None,
             insecure: bool = False, extra_headers: dict | None = None,
             allow_404: bool = False):
    headers = {"Authorization": "Bearer " + token}
    headers.update(extra_headers or {})
    data = None
    if obj is not None:
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    ctx = None
    if url.startswith("https://"):
        if insecure:
            ctx = ssl._create_unverified_context()
        else:
            ctx = ssl.create_default_context(cafile=cafile)
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 404 and allow_404:
            return None
        try:
            detail = json.loads(e.read().decode("utf-8")).get("error")
        except Exception:  # noqa: BLE001
            detail = str(e)
        raise RuntimeError("sync HTTP %s: %s" % (e.code, detail))
    except urllib.error.URLError as e:
        raise RuntimeError("sync 连接失败：%s" % e.reason)


def push(store, base_url: str, token: str, name: str, *, cafile: str | None = None,
         insecure: bool = False, force: bool = False) -> dict:
    tok = _token_from(token)
    if not NAME_RE.match(name or ""):
        raise ValueError("同步 name 非法：只允许 [A-Za-z0-9._-]{1,64}")
    b = bundle.make_bundle(store)
    url = _url(_base_url(base_url), name)
    headers = {}
    if not force:
        last = store.meta_get("sync.sha." + name)
        if not last:
            headers["If-None-Match"] = "*"
        else:
            headers["If-Match"] = str(last)
    r = _request(url, tok, method="PUT", obj=b, cafile=cafile, insecure=insecure,
                 extra_headers=headers)
    if not r.get("ok"):
        raise RuntimeError("sync push 失败：%s" % r.get("error"))
    store.meta_set("sync.sha." + name, r.get("sha256"))
    return {"name": name, "sha256": r.get("sha256"), "url": _base_url(base_url)}


def pull(store, base_url: str, token: str, name: str, *, merge: bool = False,
         cafile: str | None = None, insecure: bool = False) -> dict:
    tok = _token_from(token)
    if not NAME_RE.match(name or ""):
        raise ValueError("同步 name 非法：只允许 [A-Za-z0-9._-]{1,64}")
    b = _request(_url(_base_url(base_url), name), tok, method="GET",
                 cafile=cafile, insecure=insecure)
    r = bundle.import_data(store, b, merge=bool(merge))
    store.meta_set("sync.sha." + name, b.get("sha256"))
    r["name"] = name
    r["url"] = _base_url(base_url)
    return r


def status(store, base_url: str, token: str, name: str, *,
           cafile: str | None = None, insecure: bool = False) -> dict:
    tok = _token_from(token)
    if not NAME_RE.match(name or ""):
        raise ValueError("同步 name 非法：只允许 [A-Za-z0-9._-]{1,64}")
    local = bundle.make_bundle(store)
    remote = _request(_url(_base_url(base_url), name), tok, method="GET",
                      cafile=cafile, insecure=insecure)
    lsha, rsha = local.get("sha256"), remote.get("sha256")
    if lsha == rsha:
        store.meta_set("sync.sha." + name, rsha)
    return {"name": name, "local_sha256": lsha, "remote_sha256": rsha,
            "in_sync": lsha == rsha}
