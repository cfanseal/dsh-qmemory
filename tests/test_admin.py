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

from qmemory.core import admin, graph, scopes  # noqa: E402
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

    def test_new_console_read_surfaces(self):
        with Store(self.db) as st:
            sid, _ = st.source_add(
                title="2025 年报", kind="filing", grade="A", content="年报正文")
            st.evidence_add("k.pb", sid, stance="supports", quote="PB 处于低位",
                            locator="p.12", weight=0.8)
        code, body = _req(self.base + "/api/node?key=k.pb")
        self.assertEqual(code, 200)
        d = json.loads(body)
        self.assertEqual(d["evidence"][0]["quote"], "PB 处于低位")
        self.assertEqual(d["sources"][0]["title"], "2025 年报")
        self.assertIn("asserts", d)
        self.assertIn("reviews", d)
        code, body = _req(self.base + "/api/nodes?q=PB")
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(body)[0]["key"], "k.pb")
        code, body = _req(self.base + "/api/sources")
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(body)[0]["title"], "2025 年报")
        code, body = _req(self.base + "/api/evidence?node=k.pb")
        self.assertEqual(code, 200)
        self.assertEqual(len(json.loads(body)), 1)
        code, body = _req(self.base + "/api/spaces")
        self.assertEqual(code, 200)
        spaces = json.loads(body)
        self.assertTrue(any(s["kind"] == "project" for s in spaces))
        self.assertTrue(any(s["counts"] and s["counts"]["nodes"] == 1 for s in spaces))
        code, body = _req(self.base + "/api/review-queue")
        self.assertEqual(code, 200)
        self.assertIn("counts", json.loads(body))
        code, body = _req(self.base + "/")
        self.assertIn("记忆星云", body)
        self.assertIn("项目与", body)

    def test_console_management_writes(self):
        h = {"X-QMemory-Token": "t-secret"}
        code, body = _req(self.base + "/api/review", method="POST",
                          data={"key": "k.pb", "decision": "falsified",
                                "evidence": "估值数据反转"},
                          headers=h)
        self.assertEqual(code, 200)
        self.assertTrue(json.loads(body)["ok"])
        with Store(self.db, readonly=True) as st:
            self.assertEqual(st.node_get("k.pb")["verdict"], "falsified")
        code, body = _req(self.base + "/api/source/add", method="POST",
                          data={"title": "公告", "kind": "filing", "grade": "A",
                                "url": "https://example.com/a", "content": "正文"},
                          headers=h)
        self.assertEqual(code, 200)
        sid = json.loads(body)["id"]
        code, body = _req(self.base + "/api/evidence/add", method="POST",
                          data={"node": "k.pb", "source": sid, "quote": "引用句",
                                "locator": "p.2", "weight": 0.6},
                          headers=h)
        self.assertEqual(code, 200)
        self.assertTrue(json.loads(body)["created"])
        code, body = _req(self.base + "/api/archive", method="POST",
                          data={"key": "k.pb", "reason": "过时"},
                          headers=h)
        self.assertEqual(code, 200)
        with Store(self.db, readonly=True) as st:
            self.assertEqual(st.node_get("k.pb")["stage"], "retired")
        code, body = _req(self.base + "/api/restore", method="POST",
                          data={"key": "k.pb"}, headers=h)
        self.assertEqual(code, 200)

    def test_console_promote_with_evidence(self):
        with Store(self.db) as st:
            sid, _ = st.source_add(title="共享来源", kind="note", content="正文")
            st.evidence_add("k.pb", sid, quote="共享引用", locator="p.3")
        home = Path(self.tmp.name) / "home"
        home.mkdir()
        old = os.environ.get("QMEMORY_HOME")
        os.environ["QMEMORY_HOME"] = str(home)
        try:
            code, body = _req(self.base + "/api/promote", method="POST",
                              data={"key": "k.pb", "to": "shared"},
                              headers={"X-QMemory-Token": "t-secret"})
            self.assertEqual(code, 200)
            r = json.loads(body)
            self.assertTrue(r["ok"])
            self.assertGreaterEqual(r["evidence"], 1)
            with Store(home / "shared.db", readonly=True) as st:
                self.assertEqual(st.node_get("k.pb")["scope"], "shared")
                self.assertEqual(len(st.evidence_list(node_key="k.pb")), 1)
        finally:
            if old is None:
                os.environ.pop("QMEMORY_HOME", None)
            else:
                os.environ["QMEMORY_HOME"] = old

    def test_project_registry_and_switch_isolation(self):
        home = Path(self.tmp.name) / "home"
        home.mkdir()
        old = os.environ.get("QMEMORY_HOME")
        os.environ["QMEMORY_HOME"] = str(home)
        try:
            other = Path(self.tmp.name) / "other"
            other.mkdir()
            scopes.init_project(other, domain="other")
            odb = other / ".qmemory" / "qMemory.db"
            with Store(odb) as st:
                st.node_put("other.only", "otheronly", as_of="2026-12-20",
                            falsified_by="x")
            code, body = _req(self.base + "/api/projects/add", method="POST",
                              data={"path": str(other), "title": "Other"},
                              headers={"X-QMemory-Token": "t-secret"})
            self.assertEqual(code, 200)
            pid = json.loads(body)["project"]["pid"]
            code, body = _req(self.base + "/api/spaces")
            self.assertEqual(code, 200)
            self.assertTrue(any(s["project"] == pid for s in json.loads(body)))
            # 默认当前项目仍只有 k.pb，切换后的项目只看到 other.only。
            code, body = _req(self.base + "/api/nodes?project=" + pid)
            self.assertEqual(code, 200)
            self.assertEqual([n["key"] for n in json.loads(body)], ["other.only"])
            code, body = _req(self.base + "/api/nodes")
            self.assertEqual([n["key"] for n in json.loads(body)], ["k.pb"])
            code, body = _req(self.base + "/api/nodes?project=nope")
            self.assertEqual(code, 404)
        finally:
            if old is None:
                os.environ.pop("QMEMORY_HOME", None)
            else:
                os.environ["QMEMORY_HOME"] = old

    def test_http_sdk_client(self):
        from qmemory import QMemoryClient
        c = QMemoryClient(self.base, token="t-secret")
        self.assertEqual(c.overview()["counts"]["nodes"], 1)
        self.assertEqual(c.search("PB 分位")[0]["key"], "k.pb")
        self.assertEqual(c.get("k.pb")["node"]["key"], "k.pb")
        r = c.outcome_add("k.pb", outcome="hit", return_pct=10,
                          benchmark_return_pct=4, note="client")
        self.assertTrue(r["ok"])
        rows = c.outcomes(node="k.pb")
        self.assertEqual(len(rows), 1)
        self.assertAlmostEqual(rows[0]["alpha_pct"], 6.0)
        self.assertEqual(c.get("k.pb")["outcomes"][0]["note"], "client")
        self.assertTrue(c.spaces())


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
