# -*- coding: utf-8 -*-
"""0.5 qmemory serve：只读连接 / 每请求短连接 / token / Host / 添删读写。"""
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from qmemory.core import admin, graph  # noqa: E402
from qmemory.core.store import Store  # noqa: E402


def _req(url, *, method="GET", data=None, headers=None):
    b = None if data is None else json.dumps(data).encode("utf-8")
    h = {"Content-Type": "application/json"}
    h.update(headers or {})
    req = urllib.request.Request(url, data=b, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8")


class TestAdmin(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tmp.cleanup)
        self.db = str(Path(self.tmp.name) / ".qmemory" / "qMemory.db")
        st = Store(self.db)
        st.node_put("k.pb", "PB 分位刻画估值位置", as_of="2026-12-20",
                    falsified_by="x", trigger="PB分位")
        graph.refresh(st)
        st.close()
        self.srv, self.token = admin.make_server(self.db, port=0, readonly=False, token="t-secret")
        self.port = self.srv.server_address[1]
        self.th = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self.th.start()
        self.base = "http://127.0.0.1:%d" % self.port

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()

    def test_index_and_overview(self):
        code, body = _req(self.base + "/")
        self.assertEqual(code, 200)
        self.assertIn("qMemory 管理台", body)
        code, body = _req(self.base + "/api/overview")
        self.assertEqual(code, 200)
        o = json.loads(body)
        self.assertEqual(o["counts"]["nodes"], 1)
        self.assertIn("health", o)

    def test_search_and_node(self):
        q = urllib.parse.quote("PB 分位")
        code, body = _req(self.base + "/api/search?q=" + q + "&k=3")
        self.assertEqual(code, 200)
        rows = json.loads(body)
        self.assertTrue(rows)
        self.assertEqual(rows[0]["key"], "k.pb")
        # 只读检索不记 shown（QM-46）
        st = Store(self.db, readonly=True)
        self.assertEqual(st.node_get("k.pb")["shown"], 0)
        st.close()
        code, body = _req(self.base + "/api/node?key=" + urllib.parse.quote("k.pb"))
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(body)["node"]["key"], "k.pb")
        code, body = _req(self.base + "/api/node?key=" + urllib.parse.quote("x/a"))
        self.assertEqual(code, 404)

    def test_post_needs_token(self):
        code, _b = _req(self.base + "/api/use", method="POST", data={"key": "k.pb"})
        self.assertEqual(code, 403)      # 没 token
        code, body = _req(self.base + "/api/use", method="POST", data={"key": "k.pb"},
                          headers={"X-QMemory-Token": "t-secret"})
        self.assertEqual(code, 200)
        st = Store(self.db, readonly=True)
        self.assertEqual(st.node_get("k.pb")["hits"], 1)
        st.close()

    def test_add_requires_fields(self):
        code, body = _req(self.base + "/api/add", method="POST", data={"claim": "没必填"},
                          headers={"X-QMemory-Token": "t-secret"})
        self.assertEqual(code, 400)
        code, body = _req(self.base + "/api/add", method="POST",
                          data={"claim": "PB 分位要结合行业", "as_of": "2026-12-20",
                                "falsified_by": "x"},
                          headers={"X-QMemory-Token": "t-secret"})
        self.assertEqual(code, 200)
        self.assertTrue(json.loads(body)["ok"])

    def test_bad_host(self):
        code, _b = _req(self.base + "/api/overview", headers={"Host": "evil.example"})
        self.assertEqual(code, 403)

    def test_readonly_blocks_post(self):
        srv2, tok2 = admin.make_server(self.db, port=0, readonly=True, token="t2")
        port2 = srv2.server_address[1]
        th = threading.Thread(target=srv2.serve_forever, daemon=True)
        th.start()
        try:
            code, _ = _req("http://127.0.0.1:%d/api/use" % port2, method="POST",
                           data={"key": "k.pb"}, headers={"X-QMemory-Token": "t2"})
            self.assertEqual(code, 403)
            code, _ = _req("http://127.0.0.1:%d/api/overview" % port2)
            self.assertEqual(code, 200)
        finally:
            srv2.shutdown()
            srv2.server_close()

    def test_overview_scopes(self):
        """QM-57：serve --scopes all → overview 里带每域 counts/health（list_scopes 现场发现）。"""
        import os
        home = Path(self.tmp.name) / "home"
        home.mkdir(parents=True, exist_ok=True)
        old = os.environ.get("QMEMORY_HOME")
        os.environ["QMEMORY_HOME"] = str(home)
        db2 = str(home / "shared.db")
        s2 = Store(db2)
        s2.node_put("k.s", "共享一条", as_of="2026-12-20", falsified_by="x", scope="shared")
        s2.close()
        srv, _tok = admin.make_server(
            self.db, port=0, token="t-x",
            scope_list=[{"kind": "project", "path": self.db}])
        port = srv.server_address[1]
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            code, body = _req("http://127.0.0.1:%d/api/overview" % port)
            self.assertEqual(code, 200)
            o = json.loads(body)
            self.assertIn("scopes", o)
            kinds = [x["kind"] for x in o["scopes"]]
            self.assertEqual(kinds, ["project", "shared"])
            self.assertEqual(o["scopes"][0]["counts"]["nodes"], 1)
            # 按域检索：/api/search?domain=shared 只命中 shared
            code, b2 = _req("http://127.0.0.1:%d/api/search?q=%s&domain=shared" % (port, urllib.parse.quote("共享")))
            self.assertEqual(code, 200)
            self.assertTrue(json.loads(b2))
        finally:
            srv.shutdown()
            srv.server_close()
            if old is None:
                os.environ.pop("QMEMORY_HOME", None)
            else:
                os.environ["QMEMORY_HOME"] = old

    def test_unknown_domain_404(self):
        """QM-60：?domain=<未知> 要 404，不能静默回退到 project。"""
        code, _ = _req(self.base + "/api/graph?domain=nope")
        self.assertEqual(code, 404)
        code, _ = _req(self.base + "/api/search?q=x&domain=nope")
        self.assertEqual(code, 404)
        code, _ = _req(self.base + "/api/node?key=k.pb&domain=nope")
        self.assertEqual(code, 404)
        code, _ = _req(self.base + "/api/add", method="POST",
                       data={"claim": "x", "as_of": "2026-12-20", "falsified_by": "x",
                             "domain": "nope"},
                       headers={"X-QMemory-Token": "t-secret"})
        self.assertEqual(code, 400)

    def test_readonly_store(self):
        """QM-43：Store(readonly=True) 不走 _init_schema（不然 readonly 会炸）。"""
        st = Store(self.db, readonly=True)
        self.assertEqual(st.counts()["nodes"], 1)
        with self.assertRaises(Exception):
            st.node_put("new", "c")
        st.close()

    def test_ledger_route(self):
        code, body = _req(self.base + "/ledger")
        self.assertEqual(code, 200)
        self.assertIn("判断台账", body)
        self.assertIn("k.pb", body)


class TestAdminSchemaUpgrade(unittest.TestCase):
    def test_old_schema_readonly_api_has_visible_upgrade_hint(self):
        """A16：旧 v2 库只读打开时，admin API 给出明确 409，而不是 500/no such column。"""
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            db = str(Path(d) / ".qmemory" / "qMemory.db")
            st = Store(db)
            st.meta_set("schema_version", "2")
            st.close()
            srv, _tok = admin.make_server(db, port=0, readonly=True, token="t-secret")
            th = threading.Thread(target=srv.serve_forever, daemon=True)
            th.start()
            try:
                base = "http://127.0.0.1:%d" % srv.server_address[1]
                code, body = _req(base + "/api/system")
                self.assertEqual(code, 409)
                data = json.loads(body)
                self.assertEqual(data["code"], "schema_upgrade_required")
                self.assertIn("schema=2", data["error"])
                self.assertNotIn("no such column", data["error"].lower())
            finally:
                srv.shutdown()
                srv.server_close()


if __name__ == "__main__":
    unittest.main()
