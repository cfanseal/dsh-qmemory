# -*- coding: utf-8 -*-
"""0.11 公开 SDK + 本机项目注册 / 共享。"""
import os
import sys
import tempfile
import unittest
import contextlib
import io
import json
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import TODAY  # noqa: E402

from qmemory import QMemory  # noqa: E402
from qmemory.core import scopes  # noqa: E402
from qmemory.core.store import Store  # noqa: E402


class TestSDK(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.home = self.base / "home"
        self.home.mkdir()
        self.old_home = os.environ.get("QMEMORY_HOME")
        os.environ["QMEMORY_HOME"] = str(self.home)
        self.addCleanup(self._restore_home)
        self.pa = self.base / "proj-a"
        self.pb = self.base / "proj-b"
        self.pa.mkdir()
        self.pb.mkdir()
        scopes.init_project(self.pa, domain="proj-a")
        scopes.init_project(self.pb, domain="proj-b")
        self.dba = self.pa / ".qmemory" / "qMemory.db"
        self.dbb = self.pb / ".qmemory" / "qMemory.db"
        Store(self.dba).close()
        Store(self.dbb).close()

    def _restore_home(self):
        if self.old_home is None:
            os.environ.pop("QMEMORY_HOME", None)
        else:
            os.environ["QMEMORY_HOME"] = self.old_home

    def test_default_project_isolation_and_explicit_shared_search(self):
        with Store(self.dba) as st:
            st.node_put("a.one", "alphaonly 的判断", as_of=TODAY, falsified_by="x")
        with Store(self.dbb) as st:
            st.node_put("b.one", "betaonly 的判断", as_of=TODAY, falsified_by="x")
        with Store(self.home / "shared.db") as st:
            st.node_put("s.one", "gammaonly 共享知识", as_of=TODAY, falsified_by="x",
                        scope="shared")
        with QMemory(self.dba) as mem:
            # 默认只读当前项目，不串 shared、不串 B 项目。
            self.assertTrue(mem.search("alphaonly"))
            self.assertFalse(mem.search("gammaonly"))
            self.assertFalse(mem.search("betaonly"))
            rows = mem.search("gammaonly", scopes=("project", "shared"))
            self.assertEqual([r["key"] for r in rows], ["s.one"])

    def test_add_get_review_evidence_promote_bundle(self):
        with QMemory(self.dba, cwd=self.pa) as mem:
            r = mem.add("毛利率将回升", key="thesis.gm", as_of=TODAY,
                        falsified_by="连续两季下滑", tags="投研,估值")
            self.assertEqual(r["node"]["key"], "thesis.gm")
            aid = mem.assert_add("2027 毛利率回升", "2027-01-31", key="thesis.gm")
            mem.review("thesis.gm", "falsified", evidence="季报毛利率下滑",
                       assert_id=aid, note="先证伪")
            self.assertEqual(mem.get("thesis.gm")["node"]["verdict"], "falsified")
            mem.review("thesis.gm", "reopen", evidence="复核后重开",
                       note="重新观察", assert_id=aid)
            self.assertEqual(mem.get("thesis.gm")["node"]["verdict"], "pending")

            sid, created = mem.source_add(
                title="2025 年报", kind="filing", grade="A", url="https://example.com/ar",
                content="毛利率正文")
            self.assertTrue(created)
            eid, ecreated = mem.evidence_add(
                "thesis.gm", sid, stance="supports", quote="毛利率 42%",
                locator="p.12", weight=0.8)
            self.assertTrue(ecreated)
            detail = mem.get("thesis.gm")
            self.assertEqual(detail["evidence"][0]["id"], eid)
            self.assertEqual(detail["sources"][0]["title"], "2025 年报")

            shared = mem.promote("thesis.gm", to="shared")
            self.assertEqual(shared["to"], "shared")
            self.assertGreaterEqual(shared["evidence"], 1)
            self.assertGreaterEqual(shared["sources"], 1)
            with Store(self.home / "shared.db", readonly=True) as ss:
                self.assertEqual(ss.node_get("thesis.gm")["scope"], "shared")
                self.assertEqual(len(ss.evidence_list(node_key="thesis.gm")), 1)
                self.assertEqual(ss.source_list()[0]["title"], "2025 年报")

            out = self.base / "backup.json"
            exp = mem.export_bundle(out)
            self.assertTrue(out.exists())
            self.assertEqual(exp["counts"]["nodes"], 1)

        with QMemory(self.dbb, cwd=self.pb) as mem2:
            mem2.import_bundle(self.base / "backup.json")
            self.assertEqual(mem2.counts()["nodes"], 1)
            self.assertEqual(mem2.get("thesis.gm")["evidence"][0]["quote"], "毛利率 42%")

    def test_project_registry(self):
        r = QMemory.register_project(self.pa, title="项目 A")
        self.assertEqual(r["domain_id"], "proj-a")
        rows = QMemory.projects()
        self.assertTrue(any(x["pid"] == r["pid"] and x["exists"] for x in rows))
        self.assertTrue((self.home / "projects.db").exists())

    def test_cli_projects_add_list(self):
        from qmemory.core import cli
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = cli.main(["projects", "add", str(self.pa), "--title", "A", "--json"])
        self.assertEqual(rc, 0, err.getvalue())
        self.assertTrue(json.loads(out.getvalue())["ok"])
        out2, err2 = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out2), contextlib.redirect_stderr(err2):
            rc2 = cli.main(["projects", "--json"])
        self.assertEqual(rc2, 0, err2.getvalue())
        rows = json.loads(out2.getvalue())["data"]
        self.assertTrue(any(x["domain_id"] == "proj-a" for x in rows))


if __name__ == "__main__":
    unittest.main()
