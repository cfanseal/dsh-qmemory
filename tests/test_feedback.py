# -*- coding: utf-8 -*-
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import StoreCase  # noqa: E402

from qmemory.core import feedback  # noqa: E402


class TestFeedback(StoreCase):
    def setUp(self):
        super().setUp()
        self.add("j1", "判断一")
        self.add("j2", "判断二")
        self.add("j3", "判断三")
        self.add("f1", "事实一", kind="fact")

    def test_mark_shown(self):
        n = feedback.mark_shown(self.store, ["j1", "j2"])
        self.assertEqual(n, 2)
        self.assertEqual(self.store.node_get("j1")["shown"], 1)
        self.assertEqual(self.store.node_get("j1")["hits"], 0)

    def test_use_accepted_vs_rejected(self):
        r = feedback.use(self.store, "j1", "accepted", right=True, purpose="测试")
        self.assertEqual(r["outcome"], "accepted")
        self.assertEqual(self.store.node_get("j1")["hits"], 1)
        feedback.use(self.store, "j2", "rejected")
        self.assertEqual(self.store.node_get("j2")["hits"], 0)
        self.assertEqual(self.store.node_get("j2")["rejected"], 1)

    def test_adoption_stats(self):
        feedback.use(self.store, "j1", "accepted", right=True)
        feedback.use(self.store, "j2", "rejected")
        s = feedback.adoption_stats(self.store)
        self.assertEqual(s["judgments"], 3)          # f1 不算 judgment
        self.assertEqual(s["adopted_nodes"], 1)
        self.assertAlmostEqual(s["adoption_rate"], 1 / 3, 4)
        self.assertAlmostEqual(s["use_precision"], 0.5, 4)
        self.assertEqual(s["judged_accepted"], 1)
        self.assertEqual(s["adoption_accuracy"], 1.0)

    def test_judge_use(self):
        r = feedback.use(self.store, "j1", "accepted")
        row = feedback.judge(self.store, r["id"], False)
        self.assertEqual(row["right"], 0)
        s = feedback.adoption_stats(self.store)
        self.assertEqual(s["adoption_accuracy"], 0.0)

    def test_stats_empty_store(self):
        from qmemory.core.store import Store
        st = Store(":memory:")
        s = feedback.adoption_stats(st)
        self.assertIsNone(s["adoption_rate"])
        self.assertIsNone(s["use_precision"])
        self.assertIsNone(s["adoption_accuracy"])
        st.close()


if __name__ == "__main__":
    unittest.main()
