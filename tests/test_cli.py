# -*- coding: utf-8 -*-
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import ROOT  # noqa: E402

from qmemory.core import cli  # noqa: E402
from qmemory.core.store import Store  # noqa: E402


class TestCLI(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tmp.cleanup)
        self.db = os.path.join(self.tmp.name, "proj", ".qmemory", "qMemory.db")

    def run_cli(self, *args, expect=0):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = cli.main(["--db", self.db, *args])
        self.assertEqual(rc, expect, "stderr=%s" % err.getvalue())
        return out.getvalue()

    def test_brief_does_not_create_db_without_project(self):
        """QM-63：只有 AGENTS.md、没有项目库时，brief 不应建空库。"""
        proj = os.path.join(self.tmp.name, "rawproj")
        os.makedirs(proj)
        Path(proj, "AGENTS.md").write_text("<!-- qMemory:on -->\n", encoding="utf-8")
        old = os.getcwd()
        os.chdir(proj)
        try:
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = cli.main(["brief"])
            self.assertEqual(rc, 0, err.getvalue())
            self.assertEqual(out.getvalue(), "")
            self.assertFalse(os.path.exists(os.path.join(proj, ".qmemory")))
        finally:
            os.chdir(old)

    def test_add_requires_falsified_by(self):
        self.run_cli("init")
        out = io.StringIO()
        err = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = cli.main(["--db", self.db, "add", "缺证伪条件的判断"])
        self.assertEqual(rc, 2)
        self.assertIn("必填", err.getvalue())

    def test_escape_valve(self):
        self.run_cli("init")
        out = self.run_cli("add", "逃生阀写的判断", "--no-falsified", "--key", "esc")
        self.assertIn("escape=1", out)

    def test_full_flow(self):
        out = self.run_cli("init")
        self.assertIn("已就绪", out)

        out = self.run_cli("add", "PB 分位比绝对 PB 更能刻画估值位置", "--key", "k.pb",
                           "--trigger", "PB分位|估值", "--as-of", "2026-12-20",
                           "--falsified-by", "若分位与收益无关则证伪")
        self.assertIn("k.pb", out)
        self.run_cli("add", "主动回忆比重读更有效", "--key", "k.ar",
                     "--trigger", "主动回忆", "--as-of", "2026-12-20",
                     "--falsified-by", "若无效则证伪")

        rows = json.loads(self.run_cli("search", "PB 分位 估值", "--json"))
        self.assertEqual(rows[0]["key"], "k.pb")

        out = self.run_cli("link", "k.pb", "k.ar", "--rel", "relates", "--strength", "3")
        self.assertIn("weight", out)

        out = self.run_cli("use", "k.pb", "--outcome", "accepted", "--right", "true")
        self.assertIn("hits=1", out)

        rep = json.loads(self.run_cli("stat", "--json"))
        self.assertEqual(rep["metrics"]["adoption_rate"]["value"], 0.5)
        self.assertEqual(rep["counts"]["nodes"], 2)
        self.assertEqual(rep["counts"]["edges"], 1)

        self.run_cli("assert", "add", "到期断言", "--due", "2026-12-01", "--key", "k.pb")
        rep = json.loads(self.run_cli("verify", "--json", "--today", "2026-12-30"))
        self.assertEqual(rep["due_count"], 1)

        self.run_cli("assert", "judge", "1", "false", "--note", "反例出现")
        node = json.loads(self.run_cli("get", "k.pb", "--json"))
        self.assertEqual(node["verdict"], "falsified")

        out = self.run_cli("revise", "k.pb", "--new-claim", "PB 分位要结合行业分位看")
        self.assertIn("k.pb.v1", out)
        node = json.loads(self.run_cli("get", "k.pb", "--json"))
        self.assertEqual(node["stage"], "superseded")

        out = self.run_cli("audit", "--json")
        self.assertIn("findings", json.loads(out))

        out = self.run_cli("emerge")
        self.assertIn("涌现扫描", out)

        memdir = os.path.join(self.tmp.name, "memory")
        out = self.run_cli("export", "--dir", memdir)
        self.assertTrue(Path(memdir, "INDEX.md").exists())
        self.assertTrue(list(Path(memdir).glob("k.pb-*.md")))

        out = self.run_cli("import", "--dir", memdir)
        self.assertIn("回灌", out)

        html = os.path.join(self.tmp.name, "ui", "index.html")
        self.run_cli("ui", "-o", html)
        s = Path(html).read_text(encoding="utf-8")
        self.assertIn('id="data"', s)

        out = self.run_cli("gate", "PB 分位")
        self.assertIn("qMemory 回想", out)
        out = self.run_cli("brief")
        self.assertIn("qMemory brief", out)

    def test_db_after_subcommand(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = cli.main(["stat", "--db", self.db, "--json"])
        self.assertEqual(rc, 0, err.getvalue())
        self.assertIn("metrics", json.loads(out.getvalue()))

    def test_bench_command(self):
        out = self.run_cli("bench", "--json")
        res = json.loads(out)
        self.assertGreaterEqual(res["recall@3"], 0.95)

    def test_edge_commands(self):
        self.run_cli("add", "判断一", "--key", "a", "--as-of", "2026-12-20", "--falsified-by", "x")
        self.run_cli("add", "判断二", "--key", "b", "--as-of", "2026-12-20", "--falsified-by", "x")
        self.run_cli("link", "a", "b", "--rel", "contradicts", "--strength", "4")
        rows = json.loads(self.run_cli("edges", "--json"))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["kind4"], "tension")

    def test_errors_on_bad_key(self):
        self.run_cli("init")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = cli.main(["--db", self.db, "link", "nope1", "nope2"])
        self.assertEqual(rc, 2)


class TestConfig(unittest.TestCase):
    def test_resolve_default_db(self):
        from qmemory.core import config
        with tempfile.TemporaryDirectory() as d:
            proj = Path(d) / "proj"
            (proj / ".qmemory").mkdir(parents=True)
            (proj / ".qmemory" / "qMemory.db").write_text("x")   # 0.3：有库文件才算项目域（QM-23）
            p = config.default_db_path(cwd=str(proj / "sub"))
            self.assertEqual(p, (proj / ".qmemory" / "qMemory.db").resolve())

    def test_legacy_db_migrates(self):
        from qmemory.core import config
        with tempfile.TemporaryDirectory() as d:
            proj = Path(d) / "proj"
            qm = proj / ".qmemory"
            qm.mkdir(parents=True)
            (qm / "qmemory.db").write_text("x")
            p = config.default_db_path(cwd=str(proj))
            self.assertEqual(p.name, "qMemory.db")
            self.assertTrue(p.exists())

    def test_env_db(self):
        from qmemory.core import config
        old = os.environ.get("QMEMORY_DB")
        os.environ["QMEMORY_DB"] = str(Path(os.environ.get("TEMP", ".")) / "x_qm.db")
        try:
            self.assertEqual(config.resolve_db(None), Path(os.environ["QMEMORY_DB"]))
        finally:
            if old is None:
                os.environ.pop("QMEMORY_DB", None)
            else:
                os.environ["QMEMORY_DB"] = old


if __name__ == "__main__":
    unittest.main()
