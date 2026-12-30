# -*- coding: utf-8 -*-
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import TODAY, StoreCase  # noqa: E402

from qmemory.core import graph, recall  # noqa: E402


class TestRecall(StoreCase):
    def setUp(self):
        super().setUp()
        self.add("inv.pb", "PB 分位比绝对 PB 更能刻画估值位置",
                 title="PB 分位", trigger="PB分位|估值位置")
        self.add("learn.spaced", "间隔重复：按遗忘曲线拉长复习间隔",
                 title="间隔重复", trigger="间隔重复|复习间隔")
        self.add("create.card", "卡片盒：一条只写一个想法，用链接让想法长出来",
                 title="卡片盒", trigger="卡片盒|zettelkasten")
        graph.refresh(self.store, today=TODAY)

    def test_top1_hit(self):
        rows = recall.recall(self.store, "PB 分位怎么看估值", k=3, record_shown=False)
        self.assertTrue(rows)
        self.assertEqual(rows[0]["key"], "inv.pb")
        self.assertIn("parts", rows[0])

    def test_trigger_weight_beats_body(self):
        self.add("t.trig", "无关正文", trigger="量子纠缠")
        self.add("t.body", "这里提到量子纠缠但只是正文", trigger="")
        graph.refresh(self.store, today=TODAY)
        rows = recall.recall(self.store, "量子纠缠", k=2, record_shown=False)
        self.assertEqual(rows[0]["key"], "t.trig")
        self.assertGreater(rows[0]["parts"]["text"], rows[1]["parts"]["text"])

    def test_shown_not_hits(self):
        recall.recall(self.store, "PB 分位", k=1)
        n = self.store.node_get("inv.pb")
        self.assertEqual(n["shown"], 1)
        self.assertEqual(n["hits"], 0)
        recall.recall(self.store, "PB 分位", k=1, record_shown=False)
        self.assertEqual(self.store.node_get("inv.pb")["shown"], 1)

    def test_edge_expansion(self):
        self.add("a", "锚点知识 估值锚")
        self.add("b", "完全无关的表述 xyzzy", trigger="")
        self.store.edge_add("b", "a", "supports", strength=5.0)
        graph.refresh(self.store, today=TODAY)
        rows = recall.recall(self.store, "锚点知识", k=3, record_shown=False)
        keys = [r["key"] for r in rows]
        self.assertIn("a", keys)
        self.assertIn("b", keys)
        b = [r for r in rows if r["key"] == "b"][0]
        self.assertEqual(b["via"], "edge")
        self.assertGreater(b["parts"]["edge"], 0)

    def test_inactive_excluded_by_default(self):
        self.store.node_update("learn.spaced", stage="superseded")
        rows = recall.recall(self.store, "间隔重复 复习", k=5, record_shown=False)
        self.assertNotIn("learn.spaced", [r["key"] for r in rows])
        rows2 = recall.recall(self.store, "间隔重复 复习", k=5, include_inactive=True, record_shown=False)
        self.assertIn("learn.spaced", [r["key"] for r in rows2])

    def test_k_limit(self):
        rows = recall.recall(self.store, "想法 链接 卡片 复习 估值 分位", k=2, record_shown=False)
        self.assertLessEqual(len(rows), 2)

    def test_empty_query(self):
        self.assertEqual(recall.recall(self.store, "", k=3), [])

    def test_optional_embedding(self):
        def fake_embed(text):
            v = [0.0, 0.0, 0.0]
            if "估值" in text or "valuation" in text:
                v[0] += 1.0
            if "学习" in text:
                v[1] += 1.0
            if "创意" in text:
                v[2] += 1.0
            return v

        self.add("sem.only", "位置高低的分位刻度", title="位置刻度", trigger="")
        graph.refresh(self.store, today=TODAY)
        rows = recall.recall(self.store, "valuation", k=3, record_shown=False, embedder=fake_embed)
        keys = [r["key"] for r in rows]
        self.assertIn("inv.pb", keys)   # 含「估值」→ cosine 命中
        pb = [r for r in rows if r["key"] == "inv.pb"][0]
        self.assertGreater(pb["parts"]["cosine"], 0)
        self.assertEqual(pb["via"], "embedding")

    def test_tokens_include_cjk_bigrams(self):
        self.assertIn("估值", recall.tokenize("估值"))
        self.assertIn("pbcheck", recall.tokenize("PBcheck"))
        self.assertEqual(recall.tokenize(""), [])


if __name__ == "__main__":
    unittest.main()
