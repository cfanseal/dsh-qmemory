# -*- coding: utf-8 -*-
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import TODAY, StoreCase  # noqa: E402

from qmemory.core import feedback, score  # noqa: E402


class TestMetrics(StoreCase):
    def test_empty_store_is_none_not_zero(self):
        m = score.metrics(self.store, today=TODAY)
        self.assertIsNone(m["adoption_rate"])
        self.assertIsNone(m["use_precision"])
        self.assertIsNone(m["stale_rate"])
        self.assertIsNone(m["edge_density"])
        self.assertIsNone(m["emergence_conversion"])
        self.assertIsNone(score.star_health(m))
        rep = score.report(self.store, today=TODAY)
        self.assertIsNone(rep["health"])
        self.assertEqual(rep["counts"]["nodes"], 0)

    def test_values(self):
        self.add("j1", "判断一", as_of="2026-01-01")   # 过期未复员
        self.add("j2", "判断二", as_of="2026-12-20")
        self.add("j3", "判断三", as_of="2026-12-20")
        self.add("f1", "事实一", kind="fact", as_of="2026-12-20")
        feedback.use(self.store, "j1", "accepted")
        feedback.use(self.store, "j2", "rejected")
        self.store.edge_add("j1", "j2", "supports")
        self.store.edge_add("j2", "j3", "same_family")

        m = score.metrics(self.store, today=TODAY)
        self.assertEqual(m["adoption_rate"], 1 / 3)
        self.assertEqual(m["use_precision"], 0.5)
        self.assertEqual(m["stale_rate"], 1 / 4)        # 4 个带 as_of 的活跃节点，1 个过期
        self.assertEqual(m["edge_density"], 2 / 4)      # 2 边 / 4 节点
        self.assertEqual(m["valid_edge_ratio"], 1.0)
        self.assertIsNone(m["emergence_conversion"])    # 还没有候选处理
        h = score.star_health(m)
        self.assertIsNotNone(h)
        self.assertGreaterEqual(h, 0.0)
        self.assertLessEqual(h, 1.0)

    def test_emergence_conversion_enters_metric(self):
        c1, _ = self.store.cand_add("tension", {"keys": ["a", "b"]})
        c2, _ = self.store.cand_add("isolated", {"keys": ["c"]})
        self.store.cand_resolve(c1, "accepted")
        self.store.cand_resolve(c2, "dismissed")
        m = score.metrics(self.store, today=TODAY)
        self.assertEqual(m["emergence_conversion"], 0.5)

    def test_report_has_formula_for_every_metric(self):
        self.add("j1", "判断")
        rep = score.report(self.store, today=TODAY)
        self.assertEqual(set(rep["metrics"]), set(score.METRICS))
        for name, m in rep["metrics"].items():
            self.assertTrue(str(m["formula"]).strip(), name)
            self.assertTrue(str(m["label"]).strip(), name)
            self.assertIn("value", m)
        self.assertIn("health_formula", rep)

    def test_metric_formulas_documented(self):
        for name, meta in score.METRICS.items():
            self.assertGreater(len(meta["formula"]), 5, name)


if __name__ == "__main__":
    unittest.main()
