# -*- coding: utf-8 -*-
"""0.7 判断台账页。"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import TODAY, StoreCase  # noqa: E402

from qmemory.core import cli, ledger_ui, review  # noqa: E402


class TestLedgerUi(StoreCase):
    def test_render_contains_ledger_sections(self):
        self.add("a", "A 判断")
        self.add("b", "B 判断")
        self.store.edge_add("a", "b", "supports")
        aid = self.store.assert_add("到期断言", "2026-12-01", key="a")
        review.apply_review(self.store, "a", "falsified", evidence="证据正文",
                            assert_id=aid, actor="user", requested_by="model",
                            confidence_after=0.7)
        html = ledger_ui.render_html(self.store)
        for token in ("判断台账", "复核队列", "open impacts", "A 判断", "证据正文",
                      "置信度校准", "confidence_brier", "a-[supports]-&gt;b"):
            self.assertIn(token, html)

    def test_cli_writes_html(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            db = os.path.join(d, ".qmemory", "qMemory.db")
            out = os.path.join(d, "ledger.html")
            o, e = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
                rc = cli.main(["--db", db, "add", "判断", "--as-of", "2026-12-20",
                               "--falsified-by", "反例", "--key", "a"])
            self.assertEqual(rc, 0, e.getvalue())
            o, e = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
                rc = cli.main(["--db", db, "ledger", "-o", out])
            self.assertEqual(rc, 0, e.getvalue())
            self.assertTrue(os.path.exists(out))
            with open(out, encoding="utf-8") as fh:
                self.assertIn("判断台账", fh.read())


if __name__ == "__main__":
    unittest.main()
