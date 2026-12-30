# -*- coding: utf-8 -*-
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import TODAY, StoreCase  # noqa: E402

from qmemory.core import emerge, graph  # noqa: E402


class TestEmerge(StoreCase):
    def test_tension_candidate(self):
        self.add("a", "判断 A")
        self.add("b", "判断 B")
        self.store.edge_add("a", "b", "contradicts", strength=4.0)
        graph.refresh(self.store, today=TODAY)
        r = emerge.scan(self.store)
        self.assertEqual(r["new"], 1)
        cands = self.store.cand_list(status="open")
        self.assertEqual(cands[0]["kind"], "tension")
        self.assertEqual(cands[0]["payload"]["keys"], ["a", "b"])

    def test_question_candidate(self):
        self.add("q1", "这个行业的产能什么时候出清？", kind="question")
        graph.refresh(self.store, today=TODAY)
        emerge.scan(self.store)
        kinds = [c["kind"] for c in self.store.cand_list(status="open")]
        self.assertIn("question", kinds)

    def test_isolated_bright_node(self):
        self.add("solo", "一条被判定成立的孤立判断", verdict="supported", as_of=TODAY)
        graph.refresh(self.store, today=TODAY)
        self.assertGreaterEqual(self.store.node_get("solo")["brightness"], 0.5)
        emerge.scan(self.store)
        kinds = [c["kind"] for c in self.store.cand_list(status="open")]
        self.assertIn("isolated", kinds)

    def test_idempotent(self):
        self.add("a", "判断 A")
        self.add("b", "判断 B")
        self.store.edge_add("a", "b", "contradicts")
        r1 = emerge.scan(self.store)
        r2 = emerge.scan(self.store)
        self.assertGreaterEqual(r1["new"], 1)
        self.assertEqual(r2["new"], 0)
        self.assertEqual(len(self.store.cand_list()), r1["open"])

    def test_accept_dismiss_and_conversion(self):
        self.add("a", "判断 A")
        self.add("b", "判断 B")
        self.store.edge_add("a", "b", "contradicts")
        emerge.scan(self.store)
        c = self.store.cand_list(status="open")[0]
        emerge.accept(self.store, c["id"])
        self.assertEqual(emerge.conversion_rate(self.store), 1.0)
        # 同指纹不再重开
        r = emerge.scan(self.store)
        self.assertEqual(r["new"], 0)
        self.assertEqual(self.store.cand_get(c["id"])["status"], "accepted")

        self.add("c", "判断 C")
        self.add("d", "判断 D")
        self.store.edge_add("c", "d", "juxtaposes")
        emerge.scan(self.store)
        c2 = [x for x in self.store.cand_list(status="open")][0]
        emerge.dismiss(self.store, c2["id"])
        self.assertEqual(emerge.conversion_rate(self.store), 0.5)


if __name__ == "__main__":
    unittest.main()
