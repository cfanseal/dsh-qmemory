# -*- coding: utf-8 -*-
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import TODAY, StoreCase  # noqa: E402

from qmemory.core import graph  # noqa: E402


class TestFormulas(unittest.TestCase):
    def test_infer_kind4(self):
        self.assertEqual(graph.infer_kind4("supports"), "semantic")
        self.assertEqual(graph.infer_kind4("contradicts"), "tension")
        self.assertEqual(graph.infer_kind4("asks"), "pending")
        self.assertEqual(graph.infer_kind4("cooccurs"), "cooccur")
        self.assertEqual(graph.infer_kind4("totally_unknown"), "semantic")

    def test_edge_weight(self):
        self.assertAlmostEqual(graph.edge_weight(kind4="semantic", rel="supports", strength=5), 1.0, 4)
        self.assertAlmostEqual(graph.edge_weight(kind4="semantic", rel="supports", strength=3), 0.6, 4)
        self.assertAlmostEqual(graph.edge_weight(kind4="cooccur", rel="cooccurs", strength=5), 0.2, 4)
        self.assertAlmostEqual(graph.edge_weight(kind4="tension", rel="contradicts", strength=5, cross_validate=2), 1.6, 4)
        # strength 超 5 封顶
        self.assertAlmostEqual(graph.edge_weight(kind4="semantic", rel="supports", strength=50), 1.0, 4)

    def test_star_grade(self):
        self.assertEqual(graph.star_grade(0.0), 1)
        self.assertEqual(graph.star_grade(0.19), 1)
        self.assertEqual(graph.star_grade(0.25), 2)
        self.assertEqual(graph.star_grade(0.99), 5)
        self.assertEqual(graph.star_grade(1.0), 5)


class TestBrightness(StoreCase):
    def test_explain_components_sum(self):
        self.add("a", "A", verdict="supported", as_of=TODAY)
        self.store.node_update("a", hits=3)
        n = self.store.node_get("a")
        n["degree"] = 2
        d = graph.explain_brightness(n, max_hits=3, max_degree=4, today=TODAY)
        manual = (0.4 * d["norm_hits"] + 0.3 * d["recency"] + 0.2 * d["confidence"]
                  + 0.1 * d["norm_degree"]) * d["stage_factor"]
        self.assertAlmostEqual(d["brightness"], round(min(1.0, manual), 4), places=4)
        self.assertGreater(d["brightness"], 0.0)
        self.assertIn("formula", d)

    def test_decay_by_idle_weeks(self):
        """hits 相同，久不用的节点 hits_eff 更小（×0.95/周）。"""
        self.add("old", "OLD", as_of=TODAY)
        n = self.store.node_get("old")
        n["hits"] = 4
        n["last_used"] = "2026-06-01"   # 约 30 周前
        old_eff = graph.effective_hits(n, TODAY)
        n["last_used"] = TODAY
        new_eff = graph.effective_hits(n, TODAY)
        self.assertLess(old_eff, new_eff)
        self.assertAlmostEqual(new_eff, 4.0, 4)

    def test_recency_half_life(self):
        n = {"as_of": "2026-11-30"}   # 30 天前
        self.assertAlmostEqual(graph.recency(n, TODAY), 0.5, places=2)
        n2 = {"as_of": TODAY}
        self.assertAlmostEqual(graph.recency(n2, TODAY), 1.0, places=4)

    def test_verdict_confidence(self):
        self.assertEqual(graph.confidence({"verdict": "supported"}), 1.0)
        self.assertEqual(graph.confidence({"verdict": "pending"}), 0.5)
        self.assertEqual(graph.confidence({"verdict": "falsified"}), 0.1)

    def test_superseded_gets_stage_factor(self):
        self.add("a", "A", as_of=TODAY)
        self.add("b", "B", as_of=TODAY, stage="superseded")
        graph.refresh(self.store, today=TODAY)
        a = self.store.node_get("a")
        b = self.store.node_get("b")
        self.assertGreater(a["brightness"], b["brightness"])


class TestRefreshAndConstellations(StoreCase):
    def test_refresh_degrees_and_stars(self):
        for k in ("a", "b", "c"):
            self.add(k, "claim " + k)
        self.store.edge_add("a", "b", "supports", strength=5.0)
        self.store.edge_add("b", "c", "same_mechanism", strength=4.0)
        r = graph.refresh(self.store, today=TODAY)
        self.assertEqual(r["nodes"], 3)
        self.assertEqual(r["edges"], 2)
        self.assertEqual(self.store.node_get("b")["degree"], 2)
        self.assertEqual(self.store.node_get("a")["degree"], 1)
        for n in self.store.node_list():
            self.assertGreaterEqual(n["stars"], 1)
            self.assertLessEqual(n["stars"], 5)
            self.assertGreaterEqual(n["brightness"], 0.0)
            self.assertLessEqual(n["brightness"], 1.0)

    def test_constellations(self):
        for k in ("a", "b", "c", "d"):
            self.add(k, "claim " + k)
        self.store.edge_add("a", "b", "supports")
        self.store.edge_add("b", "c", "supports")
        graph.refresh(self.store, today=TODAY)
        cons = graph.constellations(self.store)
        self.assertEqual(cons, [["a", "b", "c"]])
        # d 单独 → 不算星座（<3）
        self.assertEqual(len(graph.constellations(self.store, min_size=1)), 2)

    def test_cooccur_edge_not_in_constellation(self):
        for k in ("a", "b", "c"):
            self.add(k, "claim " + k)
        self.store.edge_add("a", "b", "cooccurs")
        self.store.edge_add("b", "c", "cooccurs")
        graph.refresh(self.store, today=TODAY)
        self.assertEqual(graph.constellations(self.store), [])

    def test_star_map_shape(self):
        self.add("a", "A")
        self.add("b", "B")
        self.store.edge_add("a", "b", "supports")
        graph.refresh(self.store, today=TODAY)
        sm = graph.star_map(self.store, today=TODAY)
        self.assertEqual(len(sm["nodes"]), 2)
        self.assertEqual(len(sm["edges"]), 1)
        self.assertIn("constellations", sm)
        self.assertIn("stats", sm)

    def test_star_map_max_nodes_filters_edges(self):
        for k in ("a", "b", "c"):
            self.add(k, "claim " + k)
        self.store.edge_add("a", "b", "supports")
        self.store.edge_add("b", "c", "supports")
        graph.refresh(self.store, today=TODAY)
        sm = graph.star_map(self.store, today=TODAY, max_nodes=2)
        self.assertEqual(len(sm["nodes"]), 2)
        self.assertEqual(sm["total_nodes"], 3)
        live = {n["key"] for n in sm["nodes"]}
        self.assertTrue(all(e["a"] in live and e["b"] in live for e in sm["edges"]))


if __name__ == "__main__":
    unittest.main()
