# -*- coding: utf-8 -*-
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import TODAY, StoreCase  # noqa: E402

from qmemory.core import verify  # noqa: E402


class TestAssertions(StoreCase):
    def test_due_filter(self):
        a1 = verify.add_assertion(self.store, "已到期", "2026-12-01")
        a2 = verify.add_assertion(self.store, "还没到期", "2027-01-15")
        due = verify.due_assertions(self.store, today=TODAY)
        ids = [a["id"] for a in due]
        self.assertIn(a1, ids)
        self.assertNotIn(a2, ids)

    def test_judge_false_sets_falsified(self):
        self.add("inv.x", "一个判断")
        aid = verify.add_assertion(self.store, "该判断被证伪", "2026-12-01", key="inv.x")
        verify.judge_assertion(self.store, aid, "false", note="反例")
        self.assertEqual(self.store.assert_get(aid)["status"], "false")
        self.assertEqual(self.store.node_get("inv.x")["verdict"], "falsified")

    def test_judge_true_sets_supported(self):
        self.add("inv.y", "另一个判断")
        aid = verify.add_assertion(self.store, "该判断成立", "2026-12-01", key="inv.y")
        verify.judge_assertion(self.store, aid, "true", note="证据支持")
        self.assertEqual(self.store.node_get("inv.y")["verdict"], "supported")
        # 已判的断言不再出现在到期列表
        self.assertEqual([a["id"] for a in verify.due_assertions(self.store, TODAY)], [])

    def test_void_keeps_verdict(self):
        self.add("inv.z", "判断")
        aid = verify.add_assertion(self.store, "作废", "2026-12-01", key="inv.z")
        verify.judge_assertion(self.store, aid, "void")
        self.assertEqual(self.store.node_get("inv.z")["verdict"], "pending")


class TestStale(StoreCase):
    def test_stale_nodes(self):
        self.add("old", "老知识", as_of="2026-01-01")
        self.add("fresh", "新知识", as_of="2026-12-20")
        self.add("old_supported", "已判成立的老知识", as_of="2026-01-01", verdict="supported")
        stale = verify.stale_nodes(self.store, today=TODAY, ttl_days=90)
        self.assertEqual([n["key"] for n in stale], ["old"])

    def test_ttl_parameter(self):
        self.add("m", "三个月前", as_of="2026-09-15")      # 距 12-30 共 106 天
        self.assertEqual(len(verify.stale_nodes(self.store, TODAY, ttl_days=90)), 1)
        self.assertEqual(len(verify.stale_nodes(self.store, TODAY, ttl_days=120)), 0)
        self.add("m2", "11-15 的知识", as_of="2026-11-15")   # 距 12-30 共 45 天
        self.assertEqual(len(verify.stale_nodes(self.store, TODAY, ttl_days=60)), 1)

    def test_report(self):
        self.add("old", "老知识", as_of="2026-01-01")
        verify.add_assertion(self.store, "到期", "2026-12-01")
        rep = verify.report(self.store, today=TODAY)
        self.assertEqual(rep["due_count"], 1)
        self.assertEqual(rep["stale_count"], 1)
        self.assertEqual(rep["asserts"]["pending"], 1)
        self.assertEqual(rep["verdicts"]["pending"], 1)
        self.assertEqual(rep["today"], TODAY)


if __name__ == "__main__":
    unittest.main()
