# -*- coding: utf-8 -*-
"""0.3 多域：scopes.resolve / recall(scope=) / gate.turn_scoped / CLI --cwd / migrate-scope。"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import TODAY  # noqa: E402

from qmemory.core import cli, config, gate, graph, recall, revise, scopes  # noqa: E402
from qmemory.core.store import Store  # noqa: E402


def _mkproj(base: Path, name="proj", *, init=True):
    proj = base / name
    qm = proj / ".qmemory"
    qm.mkdir(parents=True, exist_ok=True)
    if init:
        (qm / "scope.json").write_text(
            json.dumps({"id": name, "scopes": ["project", "harness", "shared", "profile"]}),
            encoding="utf-8")
        with Store(qm / "qMemory.db") as st:
            st.node_put("k.proj", "项目内的一条判断", as_of=TODAY, falsified_by="x",
                        trigger="项目 判断")
    return proj


class TestResolve(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.home = self.base / "home"
        (self.home).mkdir(parents=True, exist_ok=True)
        self._old_home = os.environ.get("QMEMORY_HOME")
        self._old_har = os.environ.get("QMEMORY_HARNESS")
        os.environ["QMEMORY_HOME"] = str(self.home)
        os.environ.pop("QMEMORY_HARNESS", None)
        # 用户级库
        with Store(self.home / "shared.db") as st:
            st.node_put("k.shared", "共享域的一条", as_of=TODAY, falsified_by="x", scope="shared")
        with Store(self.home / "profile.db") as st:
            st.node_put("k.prof", "个人偏好", as_of=TODAY, falsified_by="x", scope="profile")

    def tearDown(self):
        if self._old_home is None:
            os.environ.pop("QMEMORY_HOME", None)
        else:
            os.environ["QMEMORY_HOME"] = self._old_home
        if self._old_har is None:
            os.environ.pop("QMEMORY_HARNESS", None)
        else:
            os.environ["QMEMORY_HARNESS"] = self._old_har

    def test_resolve_layers(self):
        proj = _mkproj(self.base)
        got = scopes.resolve(str(proj))
        kinds = [x["kind"] for x in got]
        self.assertEqual(kinds, ["project", "shared", "profile"])
        self.assertEqual(got[0]["id"], "proj")

    def test_harness_explicit_only(self):
        proj = _mkproj(self.base)
        (self.home / "harness").mkdir(parents=True, exist_ok=True)
        with Store(self.home / "harness" / "dsh.db") as st:
            st.node_put("k.dsh", "DSH 宿主知识", as_of=TODAY, falsified_by="x", scope="harness:dsh")
        # 没设 QMEMORY_HARNESS → 不读 harness
        self.assertNotIn("harness", [x["kind"] for x in scopes.resolve(str(proj))])
        os.environ["QMEMORY_HARNESS"] = "dsh"
        self.assertIn("harness", [x["kind"] for x in scopes.resolve(str(proj))])
        os.environ["QMEMORY_HARNESS"] = "dsh"
        (self.home / "harness" / "dsh.db").exists()

    def test_harness_id_validation(self):
        os.environ["QMEMORY_HARNESS"] = "dsh"
        self.assertEqual(config.harness_id(), "dsh")
        for bad in ("../../evil", "C:/Windows/Temp/x", "a/b", "", "A B"):
            os.environ["QMEMORY_HARNESS"] = bad
            self.assertIsNone(config.harness_id(), bad)
        with self.assertRaises(ValueError):
            config.harness_db("../../evil")

    def test_gate_explicit_scopes_without_project(self):
        """QM-61：显式 --scopes shared 在非项目目录也应按选择读 shared 库（不被 project 门槛挡掉）。"""
        d = self.base / "no_proj"
        d.mkdir(parents=True, exist_ok=True)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = cli.main(["gate", "共享", "--cwd", str(d), "--scopes", "shared"])
        self.assertEqual(rc, 0)
        s = out.getvalue()
        self.assertTrue(s.strip(), "显式 --scopes shared 不该是空输出")
        self.assertIn("k.shared", s)

    def test_home_dir_not_treated_as_project(self):
        """QM-23：~/.qmemory 只有 profile.db，不能被当成项目域。"""
        sub = self.home / "somewhere"
        sub.mkdir(parents=True, exist_ok=True)
        self.assertIsNone(config.find_project_root(str(sub)))
        p = config.default_db_path(cwd=str(sub))
        self.assertEqual(p, sub / ".qmemory" / "qMemory.db")


class TestScopeRecall(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tmp.cleanup)
        self.st = Store(":memory:")
        self.addCleanup(self.st.close)
        self.st.node_put("a.proj", "PB 分位刻画估值位置", as_of=TODAY, falsified_by="x",
                         trigger="PB分位|估值", scope="project")
        self.st.node_put("b.shared", "PB 分位在别的项目也适用", as_of=TODAY, falsified_by="x",
                         trigger="PB分位", scope="shared")
        graph.refresh(self.st, today=TODAY)

    def test_recall_scope_filter(self):
        rows = recall.recall(self.st, "PB 分位", k=5, scope="project", record_shown=False)
        self.assertTrue(rows)
        self.assertTrue(all(r["scope"] == "project" for r in rows))
        rows2 = recall.recall(self.st, "PB 分位", k=5, scope=("project", "shared"), record_shown=False)
        self.assertTrue({r["key"] for r in rows2} >= {"a.proj", "b.shared"})

    def test_no_brightness_fill(self):
        """QM-02：无关 query 不再返回纯亮度填充项。"""
        rows = recall.recall(self.st, "zzzz 毫不相干", k=5, record_shown=False)
        self.assertEqual(rows, [])

    def test_no_seed_in_edge_part(self):
        """QM-03：没有边的种子节点 parts.edge 必须 0。"""
        rows = recall.recall(self.st, "PB 分位", k=5, record_shown=False)
        a = [r for r in rows if r["key"] == "a.proj"][0]
        self.assertEqual(a["parts"]["edge"], 0.0)


class TestGateScoped(unittest.TestCase):
    def setUp(self):
        self.s1 = Store(":memory:")
        self.s2 = Store(":memory:")
        self.addCleanup(self.s1.close)
        self.addCleanup(self.s2.close)
        for i in range(6):
            self.s1.node_put("p.%02d" % i, "项目知识 %d：PB 分位与估值位置" % i,
                             as_of=TODAY, falsified_by="x", trigger="PB分位", scope="project")
            self.s2.node_put("s.%02d" % i, "共享知识 %d：PB 分位与估值" % i,
                             as_of=TODAY, falsified_by="x", trigger="PB分位", scope="shared")
        graph.refresh(self.s1, today=TODAY)
        graph.refresh(self.s2, today=TODAY)

    def test_merged_rrf_and_budget(self):
        out = gate.turn_scoped([("project", self.s1), ("shared", self.s2)],
                               "PB 分位 估值位置", today=TODAY)
        self.assertIn("【qMemory 回想】", out)
        self.assertIn("[项]", out)
        self.assertIn("[摊]", out)
        self.assertLessEqual(len(out), 900)
        self.assertRegex(out, r"R\d\d：")
        # 逐行累加：放不下就 break —— 行数不应无限膨胀（4 层上限）
        self.assertLessEqual(out.count("\n"), 14)

    def test_no_scope_returns_no_hit(self):
        empty = Store(":memory:")
        try:
            out = gate.turn_scoped([("project", empty)], "PB 分位", today=TODAY)
            self.assertIn("无命中", out)
        finally:
            empty.close()

    def test_cli_gate_with_cwd(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            proj = _mkproj(base)
            old = os.environ.get("QMEMORY_HOME")
            os.environ["QMEMORY_HOME"] = str(base / "home")
            out = io.StringIO()
            try:
                with contextlib.redirect_stdout(out):
                    rc = cli.main(["gate", "项目内", "--cwd", str(proj)])
            finally:
                if old is None:
                    os.environ.pop("QMEMORY_HOME", None)
                else:
                    os.environ["QMEMORY_HOME"] = old
            self.assertEqual(rc, 0)
            self.assertIn("qMemory 回想", out.getvalue())
            self.assertTrue((proj / ".qmemory" / "gate_last.json").exists())

    def test_gate_no_project_silent(self):
        with tempfile.TemporaryDirectory() as d:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = cli.main(["gate", "x", "--cwd", d])
            self.assertEqual(rc, 0)
            self.assertEqual(out.getvalue().strip(), "")


class TestWriteRouting(unittest.TestCase):
    """QM-53/54：add --scope profile/shared/harness 写对库 + meta.scope_kind 落盘。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.home = self.base / "home"
        self._old_home = os.environ.get("QMEMORY_HOME")
        self._old_har = os.environ.get("QMEMORY_HARNESS")
        os.environ["QMEMORY_HOME"] = str(self.home)
        os.environ.pop("QMEMORY_HARNESS", None)
        self.proj = _mkproj(self.base)
        self.db = self.proj / ".qmemory" / "qMemory.db"

    def tearDown(self):
        for k, old in (("QMEMORY_HOME", self._old_home), ("QMEMORY_HARNESS", self._old_har)):
            if old is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = old

    def _cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = cli.main(["--db", str(self.db), *args])
        self.assertEqual(rc, 0, out.getvalue())
        return out.getvalue()

    def test_add_scope_profile_goes_to_home(self):
        out = self._cli("add", "个人偏好：先结论后依据", "--key", "me.pref",
                        "--as-of", "2026-12-20", "--falsified-by", "x",
                        "--scope", "profile")
        self.assertIn("profile", out)
        with Store(self.home / "profile.db", readonly=True) as st:
            self.assertIsNotNone(st.node_get("me.pref"))
            self.assertEqual(st.node_get("me.pref")["scope"], "profile")
            self.assertEqual(st.meta_get("scope_kind"), "profile")
        with Store(self.db, readonly=True) as st:
            self.assertIsNone(st.node_get("me.pref"))

    def test_add_scope_harness(self):
        os.environ["QMEMORY_HARNESS"] = "dsh"
        self._cli("add", "DSH 的 cwd 可能为空", "--key", "h.dsh",
                  "--as-of", "2026-12-20", "--falsified-by", "x", "--scope", "harness")
        with Store(self.home / "harness" / "dsh.db", readonly=True) as st:
            self.assertEqual(st.node_get("h.dsh")["scope"], "harness:dsh")
            self.assertEqual(st.meta_get("scope_kind"), "harness:dsh")

    def test_scope_kind_written_on_init(self):
        self._cli("init")
        with Store(self.db, readonly=True) as st:
            self.assertEqual(st.meta_get("scope_kind"), "project")

    def test_gate_reads_profile_not_project_mix(self):
        # project 库里的 scope=profile 行不该被 gate 当 project 读（旧数据遗漏）
        with Store(self.db) as st:
            st.node_put("leak", "PROFILE 混在项目库", as_of=TODAY, falsified_by="x",
                        trigger="混读", scope="profile")
            st.meta_set("scope_kind", "project")
        # 正常走 gate 不会看到它（因为 project 库按 allowed_scope 过滤）
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cli.main(["--db", str(self.db), "gate", "混读"])
        self.assertNotIn("leak", out.getvalue())

    def test_search_scopes_uses_rrf(self):
        # 项目库 + shared 库各放一条能命中「PB分位」的
        with Store(self.db) as st:
            st.node_put("p.1", "PB 分位 项目", as_of=TODAY, falsified_by="x",
                        trigger="PB分位", scope="project")
        with Store(self.home / "shared.db") as st:
            st.node_put("s.1", "PB 分位 共享", as_of=TODAY, falsified_by="x",
                        trigger="PB分位", scope="shared")
        old = os.getcwd()
        os.chdir(self.proj)
        try:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                cli.main(["search", "PB分位", "--scopes", "project,shared", "--json"])
        finally:
            os.chdir(old)
        rows = json.loads(out.getvalue())
        self.assertTrue(rows)
        self.assertTrue(all("rrf" in r for r in rows))
        self.assertTrue(len({r["domain"] for r in rows}) >= 2)

    def test_gate_last_written_to_project_even_with_harness(self):
        os.environ["QMEMORY_HARNESS"] = "dsh"
        (self.home / "harness").mkdir(parents=True, exist_ok=True)
        with Store(self.home / "harness" / "dsh.db") as st:
            st.node_put("h.dsh", "harness 知识", as_of=TODAY, falsified_by="x",
                        trigger="harness")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cli.main(["gate", "项目", "--cwd", str(self.proj)])
        self.assertTrue((self.proj / ".qmemory" / "gate_last.json").exists())
        self.assertFalse((self.home / "harness" / "gate_last.json").exists())

    def test_audit_scope_mismatch_fires(self):
        from qmemory.core import audit
        with Store(self.db) as st:
            st.meta_set("scope_kind", "project")
            st.node_put("bad", "写错库", as_of=TODAY, falsified_by="x", scope="profile")
            r = audit.run(st, today=TODAY)
        rules = {x[0] for x in r["findings"]}
        self.assertIn("scope-mismatch", rules)


class TestPromote(unittest.TestCase):
    def test_promote_to_shared(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            base = Path(d)
            proj = _mkproj(base)
            old_home = os.environ.get("QMEMORY_HOME")
            os.environ["QMEMORY_HOME"] = str(base / "home")
            try:
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    rc = cli.main(["--db", str(proj / ".qmemory" / "qMemory.db"),
                                   "promote", "k.proj", "--to", "shared"])
                self.assertEqual(rc, 0)
                with Store(base / "home" / "shared.db", readonly=True) as st:
                    n = st.node_get("k.proj")
                    self.assertIsNotNone(n)
                    self.assertEqual(n["scope"], "shared")
                    self.assertTrue(str(n.get("origin") or "").startswith("project:"))
            finally:
                if old_home is None:
                    os.environ.pop("QMEMORY_HOME", None)
                else:
                    os.environ["QMEMORY_HOME"] = old_home


class TestMigrateScope(unittest.TestCase):
    def test_default_becomes_project(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        db = Path(tmp.name) / ".qmemory" / "qMemory.db"
        with Store(db) as st:
            st.node_put("old", "老库里的判断", as_of=TODAY, falsified_by="x")  # scope default
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = cli.main(["--db", str(db), "migrate-scope"])
        self.assertEqual(rc, 0)
        with Store(db) as st:
            self.assertEqual(st.node_get("old")["scope"], "project")


if __name__ == "__main__":
    unittest.main()
