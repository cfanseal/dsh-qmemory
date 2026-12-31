# -*- coding: utf-8 -*-
"""0.8 可移植 bundle：导出/校验/导入/非空拒绝。"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import StoreCase  # noqa: E402

from qmemory.core import bundle, review  # noqa: E402
from qmemory.core.store import Store  # noqa: E402


class TestBundle(StoreCase):
    def _seed(self):
        self.add("a", "A 判断")
        self.add("b", "B 判断")
        self.store.edge_add("a", "b", "supports")
        aid = self.store.assert_add("到期", "2026-12-01", key="a")
        review.apply_review(self.store, "a", "falsified", evidence="证据", assert_id=aid)
        self.store.use_record("a", "accepted")

    def test_export_import_roundtrip(self):
        self._seed()
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "bundle.json")
            r = bundle.export_bundle(self.store, p)
            self.assertTrue(os.path.exists(p))
            self.assertIn("nodes", r["counts"])
            data = json.loads(open(p, encoding="utf-8").read())
            self.assertEqual(data["format"], bundle.FORMAT)
            self.assertEqual(data["counts"]["nodes"], 2)
            bundle.verify_bundle(data)
            st2 = Store(":memory:")
            try:
                rr = bundle.import_bundle(st2, p)
                self.assertFalse(rr["merged"])
                self.assertEqual(st2.node_get("a")["claim"], "A 判断")
                self.assertEqual(st2.node_get("a")["verdict"], "falsified")
                self.assertEqual(len(st2.edge_list()), 1)
                self.assertEqual(st2.uses_count() if hasattr(st2, "uses_count") else len(st2.use_list()), 1)
                self.assertEqual(len(st2.conn.execute("SELECT * FROM reviews").fetchall()), 1)
                self.assertEqual(len(st2.conn.execute("SELECT * FROM impacts").fetchall()), 1)
            finally:
                st2.close()

    def test_tamper_and_nonempty(self):
        self._seed()
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "bundle.json")
            bundle.export_bundle(self.store, p)
            data = json.loads(open(p, encoding="utf-8").read())
            data["tables"]["nodes"][0]["claim"] = "被篡改"
            with self.assertRaises(ValueError):
                bundle.verify_bundle(data)
            data2 = json.loads(open(p, encoding="utf-8").read())
            st2 = Store(":memory:")
            try:
                # 目标有数据时拒绝；--merge 才覆盖。
                st2.node_put("x", "X", as_of="2026-12-20", falsified_by="反例")
                with self.assertRaises(ValueError):
                    bundle.import_bundle(st2, p)
                bundle.import_bundle(st2, p, merge=True)
                self.assertEqual(st2.node_get("a")["claim"], "A 判断")
            finally:
                st2.close()


if __name__ == "__main__":
    unittest.main()
