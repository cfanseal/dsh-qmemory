# -*- coding: utf-8 -*-
"""0.7：置信度校准 + 归档/恢复/软删除。"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import TODAY, StoreCase  # noqa: E402

from qmemory.core import archive, calibration, export, graph, recall, report, review, score  # noqa: E402
from qmemory.core.store import Store  # noqa: E402


class TestCalibration(StoreCase):
    def test_empty_is_none_not_zero(self):
        rep = calibration.report(self.store)
        self.assertEqual(rep["n"], 0)
        self.assertIsNone(rep["brier"])
        self.assertIsNone(rep["ece"])
        self.assertEqual(len(rep["bins"]), 5)
        self.assertIsNone(score.metrics(self.store, today=TODAY)["confidence_brier"])

    def test_brier_ece_recompute(self):
        self.add("a", "A")
        self.add("b", "B")
        review.apply_review(self.store, "a", "supported", evidence="支持证据",
                            confidence_after=0.8)
        review.apply_review(self.store, "b", "falsified", evidence="证伪证据",
                            confidence_after=0.2)
        rep = calibration.report(self.store)
        self.assertEqual(rep["n"], 2)
        self.assertAlmostEqual(rep["brier"], 0.04, 6)
        self.assertAlmostEqual(rep["ece"], 0.2, 6)
        self.assertAlmostEqual(rep["avg_confidence"], 0.5, 6)
        self.assertAlmostEqual(rep["outcome_rate"], 0.5, 6)
        bin02 = [b for b in rep["bins"] if b["n"] and b["lo"] == 0.2][0]
        self.assertEqual(bin02["n"], 1)
        self.assertAlmostEqual(bin02["gap"], 0.2, 6)
        m = score.metrics(self.store, today=TODAY)
        self.assertAlmostEqual(m["confidence_brier"], 0.04, 6)
        self.assertEqual(m["_detail"]["calibration_n"], 2)
        rep_score = score.report(self.store, today=TODAY)
        self.assertIn("confidence_brier", rep_score["metrics"])
        self.assertIn("formula", rep_score["metrics"]["confidence_brier"])

    def test_only_latest_confidence_review_counts(self):
        self.add("a", "A")
        review.apply_review(self.store, "a", "supported", evidence="第一次",
                            confidence_after=0.9)
        review.apply_review(self.store, "a", "supported", evidence="第二次",
                            confidence_after=0.6)
        rep = calibration.report(self.store)
        self.assertEqual(rep["n"], 1)
        self.assertAlmostEqual(rep["brier"], 0.16, 6)
        # reopen 后 verdict=pending，该节点不再贡献校准样本。
        self.add("b", "B")
        review.apply_review(self.store, "b", "falsified", evidence="坏数据",
                            confidence_after=0.4)
        review.apply_review(self.store, "b", "reopen", evidence="坏数据", note="重开")
        self.assertEqual(calibration.report(self.store)["n"], 1)

    def test_cli_json_and_stat(self):
        from qmemory.core import cli
        import contextlib
        import io
        import json
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            db = os.path.join(d, ".qmemory", "qMemory.db")
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = cli.main(["--db", db, "calibration", "--json"])
            self.assertEqual(rc, 0, err.getvalue())
            data = json.loads(out.getvalue())
            self.assertTrue(data["ok"])
            self.assertIsNone(data["data"]["brier"])
            out2, err2 = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out2), contextlib.redirect_stderr(err2):
                rc2 = cli.main(["--db", db, "stat", "--json"])
            self.assertEqual(rc2, 0, err2.getvalue())
            rep = json.loads(out2.getvalue())
            self.assertIn("confidence_brier", rep["metrics"])


class TestArchive(StoreCase):
    def test_archive_restore_and_asserts(self):
        self.add("a", "A 判断")
        aid = self.store.assert_add("待复核", "2026-12-01", key="a")
        graph.refresh(self.store, today=TODAY)
        n = archive.archive(self.store, "a", reason="过时")
        self.assertEqual(n["stage"], "retired")
        self.assertEqual(n["archive_reason"], "过时")
        self.assertTrue(n["archived_at"])
        self.assertEqual(self.store.assert_get(aid)["status"], "void")
        # 默认检索不出现；--all 能检索到。
        rows = recall.recall(self.store, "A 判断", k=5, record_shown=False)
        self.assertEqual(rows, [])
        all_rows = recall.recall(self.store, "A 判断", k=5, include_inactive=True,
                                 record_shown=False)
        self.assertEqual([r["key"] for r in all_rows], ["a"])
        # 仍可报告/查看，review 拒绝普通复核。
        rep = report.build_report(self.store, key="a")
        self.assertEqual(rep["nodes"][0]["archived_at"], n["archived_at"])
        with self.assertRaises(review.ReviewError):
            review.apply_review(self.store, "a", "supported", evidence="x")
        r = archive.restore(self.store, "a")
        self.assertEqual(r["stage"], "active")
        self.assertIsNone(r["archived_at"])
        self.assertEqual(self.store.assert_get(aid)["status"], "void")  # 断言不会复活

    def test_soft_delete_and_errors(self):
        self.add("a", "A")
        n = archive.soft_delete(self.store, "a", reason="用户删除")
        self.assertEqual(n["stage"], "retired")
        # QM-77：delete 与 archive 的落库值必须可区分。
        self.assertEqual(n["archive_reason"], "deleted: 用户删除")
        self.assertTrue(n["archive_reason"].startswith("deleted:"))
        with self.assertRaises(KeyError):
            archive.archive(self.store, "missing")
        self.add("b", "B")
        with self.assertRaises(ValueError):
            archive.restore(self.store, "b")

    def test_archive_and_delete_are_distinguishable(self):
        self.add("a", "A")
        self.add("b", "B")
        archived = archive.archive(self.store, "a", reason="同样的理由")
        deleted = archive.soft_delete(self.store, "b", reason="同样的理由")
        self.assertEqual(archived["archive_reason"], "同样的理由")
        self.assertEqual(deleted["archive_reason"], "deleted: 同样的理由")
        self.assertNotEqual(archived["archive_reason"], deleted["archive_reason"])
        # 默认 delete 仍保持旧测试/兼容期望；restore 清空两种留痕。
        self.add("c", "C")
        default_deleted = archive.soft_delete(self.store, "c")
        self.assertEqual(default_deleted["archive_reason"], "deleted")
        restored = archive.restore(self.store, "b")
        self.assertIsNone(restored["archive_reason"])
        self.assertIsNone(restored["archived_at"])

    def test_export_roundtrip_archive_fields(self):
        self.add("a", "A")
        archive.archive(self.store, "a", reason="归档测试")
        with tempfile.TemporaryDirectory() as d:
            export.export_markdown(self.store, d, today=TODAY)
            st2 = Store(":memory:")
            try:
                export.import_markdown(st2, d)
                n = st2.node_get("a")
                self.assertEqual(n["stage"], "retired")
                self.assertEqual(n["archive_reason"], "归档测试")
                self.assertTrue(n["archived_at"])
            finally:
                st2.close()


if __name__ == "__main__":
    unittest.main()
