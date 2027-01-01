# -*- coding: utf-8 -*-
"""公开 demo：脱敏 SQL、独立用户级库、qmemory demo 命令。"""

import contextlib
import io
import json
import os
import re
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from _base import ROOT
from qmemory.core import cli, graph
from qmemory.core.store import Store
from qmemory.demo import DEMO_SQL, DEMO_VERSION

PRIVATE_RE = re.compile(
    r"(?i)(thomas|quickstudy|feishu|飞书|lark|https?://|www\.|docx|密码|secret|"
    r"身份证|银行卡|手机号|邮箱|微信|私人|我的|持仓|套牢仓|成本价|个人|"
    r"[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,})"
)


def _run_demo(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = cli.main(argv)
    return rc, out.getvalue(), err.getvalue()


class TestDemo(unittest.TestCase):
    def test_sql_loads_and_is_sanitized(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "demo.db"
            con = sqlite3.connect(path)
            try:
                con.executescript(DEMO_SQL.read_text(encoding="utf-8"))
                con.commit()
                con.row_factory = sqlite3.Row
                meta = {r["key"]: r["value"] for r in con.execute("SELECT key, value FROM meta")}
                self.assertEqual(meta["demo_version"], DEMO_VERSION)
                self.assertEqual(meta["schema_version"], "6")
                self.assertEqual(json.loads(meta["demo_counts"]), {
                    "nodes": 89, "edges": 386, "uses": 3, "asserts": 1,
                })
                counts = {
                    t: con.execute("SELECT COUNT(*) FROM " + t).fetchone()[0]
                    for t in ("nodes", "edges", "uses", "asserts",
                              "sources", "evidence", "outcomes")
                }
                self.assertEqual(counts["nodes"], 89)
                self.assertEqual(counts["edges"], 386)
                self.assertEqual(counts["uses"], 3)
                self.assertEqual(counts["asserts"], 1)
                self.assertEqual(counts["sources"], 0)
                self.assertEqual(counts["evidence"], 0)
                self.assertEqual(counts["outcomes"], 0)
                rows = [dict(r) for r in con.execute("SELECT * FROM nodes")]
            finally:
                con.close()

            origins = {r["origin"] for r in rows}
            self.assertEqual(origins, {"demo:qmemory", "demo:research"})
            self.assertTrue(all(r["scope"] == "project" for r in rows))
            self.assertEqual(sum(1 for r in rows if r["origin"] == "demo:qmemory"), 15)
            self.assertEqual(sum(1 for r in rows if r["origin"] == "demo:research"), 74)
            for row in rows:
                self.assertFalse(str(row["key"]).startswith(("J-", "src.", "out:", "Brain", "scratch")))
                text = " ".join(str(row.get(k) or "") for k in (
                    "key", "title", "claim", "body", "trigger", "tags", "entities", "falsified_by",
                ))
                self.assertIsNone(PRIVATE_RE.search(text), row["key"])
                if row["origin"] == "demo:research":
                    self.assertEqual(row["body"], "")

            st = Store(path, readonly=True)
            try:
                sm = graph.star_map(st, max_nodes=400)
                self.assertEqual(sm["total_nodes"], 89)
                self.assertEqual(len(sm["nodes"]), 89)
                self.assertEqual(len(sm["edges"]), 386)
            finally:
                st.close()

    def test_prepare_only_uses_isolated_home_without_registry(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"QMEMORY_HOME": tmp}):
                rc, out, err = _run_demo(["demo", "--prepare-only", "--no-open"])
                self.assertEqual(rc, 0, err)
                self.assertIn("已加载 demo", out)
                self.assertTrue((Path(tmp) / "demo" / "demo.db").is_file())
                self.assertFalse((Path(tmp) / "projects.db").exists())
                self.assertFalse((Path(tmp) / ".qmemory").exists())

    def test_reuses_valid_demo_and_resets_on_request(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"QMEMORY_HOME": tmp}):
                rc, out, err = _run_demo(["demo", "--prepare-only", "--no-open"])
                self.assertEqual(rc, 0, err)
                db = Path(tmp) / "demo" / "demo.db"

                con = sqlite3.connect(db)
                con.execute("DELETE FROM nodes WHERE key='P-001'")
                con.commit()
                con.close()

                rc, out, err = _run_demo(["demo", "--prepare-only", "--no-open"])
                self.assertEqual(rc, 0, err)
                self.assertIn("已就绪", out)
                con = sqlite3.connect(db)
                self.assertEqual(con.execute("SELECT COUNT(*) FROM nodes").fetchone()[0], 88)
                con.close()

                rc, out, err = _run_demo(["demo", "--prepare-only", "--no-open", "--reset"])
                self.assertEqual(rc, 0, err)
                self.assertIn("已加载 demo", out)
                con = sqlite3.connect(db)
                self.assertEqual(con.execute("SELECT COUNT(*) FROM nodes").fetchone()[0], 89)
                con.close()

    def test_demo_is_packaged_with_the_wheel(self):
        self.assertTrue(DEMO_SQL.is_file())
        self.assertEqual(DEMO_SQL.name, "qmemory-demo.sql")
        pyproject = (Path(ROOT) / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn('"qmemory.demo"', pyproject)
        self.assertIn('"qmemory.demo" = ["*.sql", "*.md"]', pyproject)
        self.assertTrue((Path(ROOT) / "qmemory" / "demo" / "__init__.py").is_file())


if __name__ == "__main__":
    unittest.main()
