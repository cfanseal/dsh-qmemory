# -*- coding: utf-8 -*-
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import StoreCase  # noqa: E402

from qmemory.core.store import Store  # noqa: E402


class TestNodes(StoreCase):
    def test_put_and_get(self):
        n = self.add("a.1", "第一条判断", title="标题", trigger="触发", tags=["x", "y"])
        self.assertEqual(n["key"], "a.1")
        self.assertEqual(n["stage"], "active")
        self.assertEqual(n["verdict"], "pending")
        self.assertEqual(n["tags"], "x,y")
        self.assertEqual(self.store.node_get("a.1")["claim"], "第一条判断")
        self.assertIsNone(self.store.node_get("nope"))

    def test_update_none_keeps_old(self):
        self.add("a.1", "旧 claim", title="旧标题", body="旧正文")
        self.store.node_put("a.1", "新 claim")
        n = self.store.node_get("a.1")
        self.assertEqual(n["claim"], "新 claim")
        self.assertEqual(n["title"], "旧标题")   # None 不覆盖
        self.assertEqual(n["body"], "旧正文")

    def test_validation(self):
        with self.assertRaises(ValueError):
            self.store.node_put("", "x")
        with self.assertRaises(ValueError):
            self.store.node_put("k", "")
        with self.assertRaises(ValueError):
            self.store.node_put("k", "c", stage="bad")
        with self.assertRaises(ValueError):
            self.store.node_put("k", "c", verdict="bad")

    def test_node_list_filters(self):
        self.add("j.1", "j1", kind="judgment")
        self.add("j.2", "j2", kind="judgment", stage="superseded")
        self.add("e.1", "e1", kind="entity")
        self.assertEqual(len(self.store.node_list(kind="judgment")), 2)
        self.assertEqual(len(self.store.node_list(stage="active")), 2)
        self.assertEqual(len(self.store.node_list(kind="entity", stage="active")), 1)


class TestEdges(StoreCase):
    def test_edge_upsert(self):
        self.add("a", "A")
        self.add("b", "B")
        e1 = self.store.edge_add("a", "b", "supports", strength=5.0)
        e2 = self.store.edge_add("a", "b", "supports", strength=5.0, evidence="e2")
        self.assertEqual(e1["id"], e2["id"])
        self.assertEqual(e2["evidence"], "e2")
        self.assertEqual(len(self.store.edge_list()), 1)
        e3 = self.store.edge_add("a", "b", "contradicts", strength=5.0)
        self.assertEqual(e3["kind4"], "tension")
        self.assertEqual(len(self.store.edge_list()), 2)

    def test_edge_self_loop_rejected(self):
        self.add("a", "A")
        with self.assertRaises(ValueError):
            self.store.edge_add("a", "a")

    def test_edge_weight_formula(self):
        self.add("a", "A")
        self.add("b", "B")
        e = self.store.edge_add("a", "b", "supports", strength=5.0)
        self.assertAlmostEqual(e["weight"], 1.0, places=4)
        e = self.store.edge_add("a", "b", "cooccurs", strength=5.0)
        self.assertAlmostEqual(e["weight"], 0.2, places=4)
        e = self.store.edge_add("a", "b", "supports", strength=5.0, cross_validate=2)
        self.assertAlmostEqual(e["weight"], 2.0, places=4)

    def test_edge_list_by_key_both_sides(self):
        self.add("a", "A")
        self.add("b", "B")
        self.store.edge_add("a", "b", "supports")
        self.assertEqual(len(self.store.edge_list(key="b")), 1)
        self.assertEqual(self.store.edge_delete("b", "a"), 1)
        self.assertEqual(len(self.store.edge_list()), 0)


class TestUsesAsserts(StoreCase):
    def test_use_accepted_and_rejected(self):
        self.add("a", "A")
        self.store.use_record("a", "accepted")
        self.store.use_record("a", "accepted")
        self.store.use_record("a", "rejected")
        n = self.store.node_get("a")
        self.assertEqual(n["hits"], 2)
        self.assertEqual(n["rejected"], 1)
        self.assertEqual(len(self.store.use_list(key="a")), 3)

    def test_use_unknown_key(self):
        with self.assertRaises(KeyError):
            self.store.use_record("nope", "accepted")
        with self.assertRaises(ValueError):
            self.store.use_record("nope", "maybe")

    def test_use_judge(self):
        self.add("a", "A")
        r = self.store.use_record("a", "accepted")
        row = self.store.use_judge(r["id"], True)
        self.assertEqual(row["right"], 1)
        self.assertIsNotNone(row["judged_at"])

    def test_asserts(self):
        aid = self.store.assert_add("到期要判的断言", "2026-12-01", key="a")
        self.assertEqual(self.store.assert_get(aid)["status"], "pending")
        with self.assertRaises(ValueError):
            self.store.assert_add("bad", "not-a-date")
        with self.assertRaises(ValueError):
            self.store.assert_judge(aid, "maybe")
        self.store.assert_judge(aid, "false", note="反例出现")
        self.assertEqual(self.store.assert_get(aid)["status"], "false")
        self.assertEqual(self.store.assert_get(aid)["note"], "反例出现")


class TestCandidatesFindings(StoreCase):
    def test_candidate_idempotent(self):
        cid, created = self.store.cand_add("tension", {"keys": ["a", "b"]})
        cid2, created2 = self.store.cand_add("tension", {"keys": ["a", "b"]})
        self.assertTrue(created)
        self.assertFalse(created2)
        self.assertEqual(cid, cid2)
        self.store.cand_resolve(cid, "dismissed")
        cid3, created3 = self.store.cand_add("tension", {"keys": ["a", "b"]})
        self.assertFalse(created3)
        self.assertEqual(cid3, cid)
        self.assertEqual(self.store.cand_get(cid)["status"], "dismissed")

    def test_findings(self):
        fid = self.store.finding_upsert("strength-flat", "全部 strength 都是 3", "warn")
        self.assertEqual(self.store.finding_get(fid)["status"], "open")
        self.store.finding_set_status(fid, "waived")
        fid2 = self.store.finding_upsert("strength-flat", "全部 strength 都是 3", "warn")
        self.assertEqual(fid, fid2)
        self.assertEqual(self.store.finding_get(fid)["status"], "waived")
        with self.assertRaises(ValueError):
            self.store.finding_upsert("r", "d", "fatal")

    def test_counts_and_meta(self):
        self.add("a", "A")
        c = self.store.counts()
        self.assertEqual(c["nodes"], 1)
        self.assertEqual(self.store.schema_version(), "5")
        self.store.meta_set("k", "v")
        self.assertEqual(self.store.meta_get("k"), "v")


class TestPersist(unittest.TestCase):
    def test_file_db_roundtrip(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "sub", "q.db")
            with Store(p) as st:
                st.node_put("k", "c")
            with Store(p) as st2:
                self.assertEqual(st2.node_get("k")["claim"], "c")


if __name__ == "__main__":
    unittest.main()
