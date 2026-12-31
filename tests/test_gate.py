# -*- coding: utf-8 -*-
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import TODAY, StoreCase  # noqa: E402

from qmemory.core import gate, verify  # noqa: E402


class TestGate(StoreCase):
    def test_turn_with_hit(self):
        self.add("k.pb", "PB 分位刻画估值位置", trigger="PB分位")
        out = gate.turn(self.store, "PB 分位", today=TODAY)
        self.assertIn("【qMemory 回想】", out)
        self.assertIn("k.pb", out)
        self.assertRegex(out, r"R\d\d：")
        self.assertLessEqual(len(out), 900)
        self.assertEqual(self.store.node_get("k.pb")["shown"], 1)
        self.assertEqual(self.store.node_get("k.pb")["hits"], 0)

    def test_turn_without_hit(self):
        self.add("k.pb", "PB 分位刻画估值位置", trigger="PB分位")
        out = gate.turn(self.store, "zzz 完全无关", today=TODAY)
        self.assertIn("无命中", out)

    def test_turn_empty_query(self):
        out = gate.turn(self.store, "", today=TODAY)
        self.assertIn("无命中", out)
        self.assertRegex(out, r"R\d\d：")

    def test_pick_rule_deterministic(self):
        r1 = gate.pick_rule(TODAY)
        r2 = gate.pick_rule(TODAY)
        self.assertEqual(r1, r2)
        self.assertTrue(r1.startswith("R"))

    def test_brief(self):
        self.add("k.pb", "PB 分位刻画估值位置", trigger="PB分位")
        out = gate.brief(self.store, today=TODAY)
        self.assertIn("qMemory brief", out)
        self.assertIn("k.pb", out)
        self.assertLessEqual(len(out), 500)

    def test_structured_metadata(self):
        self.add("k.pb", "PB 分位刻画估值位置", trigger="PB分位")
        verify.add_assertion(self.store, "到期断言", "2026-12-01", key="k.pb")
        text, meta = gate.turn_scoped_meta([("project", self.store)], "PB 分位", today=TODAY)
        self.assertIn("k.pb", text)
        self.assertEqual(meta["form"], "gate")
        self.assertEqual(meta["refs"], ["k.pb"])
        self.assertEqual(meta["due"], 1)
        self.assertEqual(meta["impacts"], 0)
        self.assertTrue(meta["version"])
        btext, bmeta = gate.brief_meta(self.store, today=TODAY)
        self.assertIn("qMemory brief", btext)
        self.assertEqual(bmeta["form"], "brief")
        self.assertIn("k.pb", bmeta["refs"])

    def test_token_budget(self):
        for i in range(20):
            self.add("n%d" % i, "alpha 判断 %d 内容" % i, trigger="alpha")
        _, full = gate.turn_scoped_meta([("project", self.store)], "alpha", today=TODAY)
        text, meta = gate.turn_scoped_meta(
            [("project", self.store)], "alpha", today=TODAY, max_tokens=80)
        self.assertEqual(meta["budget_tokens"], 80)
        self.assertLessEqual(meta["approx_tokens"], 80)
        self.assertLess(len(meta["refs"]), len(full["refs"]))
        self.assertIn("【qMemory 回想】", text)


if __name__ == "__main__":
    unittest.main()
