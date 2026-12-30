# -*- coding: utf-8 -*-
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import StoreCase  # noqa: E402

from qmemory.core import revise  # noqa: E402


class TestRemember(StoreCase):
    def test_requires_as_of_and_falsified_by(self):
        with self.assertRaises(ValueError):
            revise.remember(self.store, "一条判断")
        with self.assertRaises(ValueError):
            revise.remember(self.store, "一条判断", as_of="2026-12-20")
        with self.assertRaises(ValueError):
            revise.remember(self.store, "一条判断", falsified_by="若 X 则证伪")

    def test_ok(self):
        r = revise.remember(self.store, "一条判断", key="k1", as_of="2026-12-20",
                            falsified_by="若数据反向则证伪", trigger="判断")
        n = r["node"]
        self.assertEqual(n["key"], "k1")
        self.assertEqual(n["escape_flag"], 0)
        self.assertEqual(r["escape"], False)
        self.assertEqual(r["conflicts"], [])

    def test_escape_valve_leaves_trace(self):
        r = revise.remember(self.store, "没有证伪条件的判断", allow_missing=True)
        self.assertTrue(r["escape"])
        self.assertEqual(r["node"]["escape_flag"], 1)
        self.assertTrue(r["node"]["key"].startswith("k."))

    def test_conflict_warning(self):
        revise.remember(self.store, "PB 分位比绝对 PB 更能刻画估值位置", key="a",
                        as_of="2026-12-20", falsified_by="x")
        r = revise.remember(self.store, "PB 分位比绝对 PB 更能刻画估值位置", key="b",
                            as_of="2026-12-20", falsified_by="x")
        keys = [c["key"] for c in r["conflicts"]]
        self.assertIn("a", keys)


class TestRevise(StoreCase):
    def setUp(self):
        super().setUp()
        revise.remember(self.store, "旧判断：库存周期有四个阶段", key="inv.inv",
                        as_of="2026-12-01", falsified_by="若阶段无法划分",
                        trigger="库存周期", tags="投研", body="旧正文")

    def test_note_only(self):
        r = revise.revise(self.store, "inv.inv", note="补充：四个阶段以需求方向划分")
        self.assertIsNone(r["new_key"])
        n = self.store.node_get("inv.inv")
        self.assertIn("[revise]", n["body"])
        self.assertIn("四个阶段以需求方向划分", n["body"])
        self.assertEqual(n["revise_count"], 1)

    def test_new_claim_creates_new_version(self):
        r = revise.revise(self.store, "inv.inv", note="阶段数纠正为三",
                          new_claim="库存周期有三个阶段")
        nk = r["new_key"]
        self.assertEqual(nk, "inv.inv.v1")
        new = self.store.node_get(nk)
        old = self.store.node_get("inv.inv")
        self.assertEqual(new["supersedes"], "inv.inv")
        self.assertEqual(new["kind"], old["kind"])
        self.assertEqual(new["trigger"], "库存周期")
        self.assertEqual(new["as_of"], "2026-12-01")
        self.assertEqual(new["falsified_by"], "若阶段无法划分")
        self.assertEqual(old["stage"], "superseded")
        self.assertEqual(old["superseded_by"], nk)
        self.assertEqual(old["revise_count"], 1)

    def test_revise_twice(self):
        r1 = revise.revise(self.store, "inv.inv", new_claim="版本二")
        r2 = revise.revise(self.store, "inv.inv", new_claim="版本三")
        self.assertEqual(r1["new_key"], "inv.inv.v1")
        self.assertEqual(r2["new_key"], "inv.inv.v2")

    def test_revise_errors(self):
        with self.assertRaises(KeyError):
            revise.revise(self.store, "nope", note="x")
        with self.assertRaises(ValueError):
            revise.revise(self.store, "inv.inv")


if __name__ == "__main__":
    unittest.main()
