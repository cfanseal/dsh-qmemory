# -*- coding: utf-8 -*-
"""0.12 投研结果 / 复盘层：outcomes + 指标 + 报告 + bundle + CLI。"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import TODAY, StoreCase  # noqa: E402

from qmemory.core import bundle, cli, report, score  # noqa: E402
from qmemory.core.store import Store  # noqa: E402


class TestOutcomes(StoreCase):
    def test_outcome_add_idempotent_and_alpha(self):
        self.add("a", "A 判断")
        oid, created = self.store.outcome_add(
            "a", horizon="1Y", evaluated_at="2027-01-31", outcome="hit",
            return_pct=12.5, benchmark_return_pct=5.0, max_drawdown_pct=-8,
            catalyst_hit=True, note="首版复盘")
        self.assertTrue(created)
        row = self.store.outcome_get(oid)
        self.assertAlmostEqual(row["alpha_pct"], 7.5)
        self.assertEqual(row["node_title"], "A 判断")
        self.assertEqual(row["note"], "首版复盘")

        oid2, created2 = self.store.outcome_add(
            "a", horizon="1Y", evaluated_at="2027-01-31", outcome="partial",
            return_pct=13.0, benchmark_return_pct=5.0, catalyst_hit=False,
            note="修正")
        self.assertEqual(oid, oid2)
        self.assertFalse(created2)
        row = self.store.outcome_get(oid)
        self.assertEqual(row["outcome"], "partial")
        self.assertAlmostEqual(row["alpha_pct"], 8.0)
        self.assertEqual(row["catalyst_hit"], 0)
        self.assertEqual(self.store.counts()["outcomes"], 1)

        with self.assertRaises(ValueError):
            self.store.outcome_add("a", outcome="nope")
        with self.assertRaises(KeyError):
            self.store.outcome_add("missing", outcome="hit")
        with self.assertRaises(ValueError):
            self.store.outcome_add("a", outcome="hit", evaluated_at="2027-99-99")
        with self.assertRaises(KeyError):
            self.store.outcome_add("a", outcome="hit", source_id=9999)

    def test_outcome_metrics_report_and_redact(self):
        self.add("a", "A 判断", kind="judgment")
        self.add("b", "B 判断", kind="judgment")
        self.store.outcome_add("a", outcome="hit", return_pct=10,
                               benchmark_return_pct=4)
        self.store.outcome_add("b", outcome="miss", return_pct=-2,
                               benchmark_return_pct=3)
        m = score.metrics(self.store, today=TODAY)
        self.assertEqual(m["outcome_coverage"], 1.0)
        self.assertEqual(m["outcome_hit_rate"], 0.5)
        self.assertAlmostEqual(m["outcome_avg_alpha"], 0.5)
        self.assertEqual(m["evidence_coverage"], 0.0)
        rep = report.build_report(self.store)
        self.assertEqual(len(rep["outcomes"]), 2)
        self.assertEqual(rep["counts"]["outcomes"], 2)
        md = report.render_markdown(rep)
        self.assertIn("结果（outcomes）", md)
        red = report.build_report(self.store, redact=True)
        self.assertTrue(all(o["note"] == "[REDACTED]" for o in red["outcomes"]))

    def test_bundle_roundtrip_outcomes(self):
        self.add("a", "A 判断")
        self.store.outcome_add("a", outcome="hit", note="bundle")
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "b.json")
            bundle.export_bundle(self.store, p)
            st2 = Store(":memory:")
            try:
                bundle.import_bundle(st2, p)
                self.assertEqual(st2.counts()["outcomes"], 1)
                self.assertEqual(st2.outcome_list()[0]["note"], "bundle")
            finally:
                st2.close()

    def test_cli_outcome_add_list(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            db = os.path.join(d, ".qmemory", "qMemory.db")
            def run(*args):
                out, err = io.StringIO(), io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    rc = cli.main(["--db", db, *args])
                self.assertEqual(rc, 0, err.getvalue())
                return out.getvalue()
            run("add", "A 判断", "--key", "a", "--as-of", "2026-12-20",
                "--falsified-by", "反例")
            out = run("outcome", "add", "a", "--outcome", "hit", "--horizon", "1Y",
                      "--evaluated-at", "2027-01-31", "--return-pct", "12.5",
                      "--benchmark-pct", "5", "--catalyst-hit", "true", "--json")
            o = json.loads(out)["data"]
            self.assertTrue(o["created"])
            self.assertAlmostEqual(o["outcome"]["alpha_pct"], 7.5)
            out = run("outcome", "list", "--node", "a", "--json")
            rows = json.loads(out)["data"]
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["outcome"], "hit")


if __name__ == "__main__":
    unittest.main()
