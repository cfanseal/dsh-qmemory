# -*- coding: utf-8 -*-
"""0.6 审计报告验收（A9 / A21 / A22）。"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import TODAY, StoreCase  # noqa: E402

from qmemory.core import impact, report, review  # noqa: E402


class TestReport(StoreCase):
    def _set_ts(self, sql: str, args):
        self.store.conn.execute(sql, args)
        self.store.conn.commit()

    def test_scope_and_key_do_not_leak_other_nodes(self):
        self.add("alpha.a", "Alpha 判断", scope="alpha")
        self.add("alpha.t", "Alpha 下游", scope="alpha")
        self.add("beta.b", "Beta 机密判断", scope="beta")
        self.store.edge_add("alpha.a", "alpha.t", "supports")
        aid = self.store.assert_add("Alpha 断言", "2026-12-01", key="alpha.a")
        review.apply_review(self.store, "alpha.a", "falsified", evidence="Alpha 证据",
                            assert_id=aid, actor="user", requested_by="model")
        self.add("alpha.a2", "Alpha 修订版", scope="alpha")
        rep = report.build_report(self.store, scope="alpha")
        self.assertEqual({n["key"] for n in rep["nodes"]}, {"alpha.a", "alpha.t", "alpha.a2"})
        self.assertTrue(all(n["scope"] == "alpha" for n in rep["nodes"]))
        self.assertEqual({r["key"] for r in rep["reviews"]}, {"alpha.a"})
        self.assertEqual({a["key"] for a in rep["asserts"]}, {"alpha.a"})
        self.assertNotIn("Beta 机密判断", report.render_markdown(rep))
        self.assertNotIn("beta.b", {n["key"] for n in rep["nodes"]})

        rep2 = report.build_report(self.store, key="alpha.a")
        self.assertEqual({n["key"] for n in rep2["nodes"]}, {"alpha.a"})
        self.assertTrue(all(r["key"] == "alpha.a" for r in rep2["reviews"]))
        self.assertNotIn("Alpha 下游", report.render_markdown(rep2))

    def test_report_full_text_and_redact(self):
        self.add("a", "A", scope="alpha")
        self.add("t", "T", scope="alpha")
        self.store.edge_add("a", "t", "supports")
        aid = self.store.assert_add("断言正文", "2026-12-01", key="a")
        review.apply_review(self.store, "a", "falsified", evidence="很敏感的证据正文",
                            assert_id=aid, actor="user", requested_by="model",
                            note="复核备注")
        self.store.use_record("a", "accepted", purpose="p")
        rep = report.build_report(self.store)
        r = rep["reviews"][0]
        self.assertEqual(r["evidence"], "很敏感的证据正文")
        self.assertEqual(r["decision"], "falsified")
        self.assertEqual(r["actor"], "user")
        self.assertEqual(r["requested_by"], "model")
        self.assertEqual(rep["asserts"][0]["text"], "断言正文")
        self.assertEqual(rep["impacts"][0]["target_key"], "t")
        self.assertEqual(rep["impacts"][0]["path"][0]["rel"], "supports")
        self.assertEqual(rep["uses"][0]["purpose"], "p")
        self.assertEqual(rep["uses_summary"]["accepted"], 1)
        md = report.render_markdown(rep)
        self.assertIn("很敏感的证据正文", md)
        self.assertIn("复核备注", md)

        red = report.build_report(self.store, redact=True)
        self.assertEqual(red["reviews"][0]["evidence"], "[REDACTED]")
        self.assertEqual(red["reviews"][0]["decision"], "falsified")
        # id/decision/时间保留
        self.assertEqual(red["reviews"][0]["id"], r["id"])
        self.assertEqual(red["reviews"][0]["created_at"], r["created_at"])
        md2 = report.render_markdown(red)
        self.assertNotIn("很敏感的证据正文", md2)
        self.assertIn("[REDACTED]", md2)
        self.assertIn("复核备注", md2)

    def test_time_filter_uses_activity_streams(self):
        self.add("old", "旧判断", scope="alpha")
        self.add("new", "新判断", scope="alpha")
        review.apply_review(self.store, "old", "supported", evidence="旧证据")
        review.apply_review(self.store, "new", "supported", evidence="新证据")
        # 旧节点/旧 review 全部落在 1 月；新节点/新 review 落在 11 月。
        self._set_ts("UPDATE nodes SET created_at=?, updated_at=? WHERE key='old'",
                     ("2026-01-01T00:00:00", "2026-01-01T00:00:00"))
        self._set_ts("UPDATE nodes SET created_at=?, updated_at=? WHERE key='new'",
                     ("2026-11-01T00:00:00", "2026-11-01T00:00:00"))
        self._set_ts("UPDATE reviews SET created_at=? WHERE key='old'",
                     ("2026-01-02T00:00:00",))
        self._set_ts("UPDATE reviews SET created_at=? WHERE key='new'",
                     ("2026-11-02T00:00:00",))
        rep = report.build_report(self.store, scope="alpha", since="2026-10-01")
        self.assertEqual([n["key"] for n in rep["nodes"]], ["new"])
        self.assertEqual([r["key"] for r in rep["reviews"]], ["new"])
        # key 报告保留主体与修订链，即使它本身在时间范围外。
        rep_key = report.build_report(self.store, key="old", since="2026-10-01")
        self.assertEqual([n["key"] for n in rep_key["nodes"]], ["old"])
        self.assertEqual(rep_key["reviews"], [])
        # 原始数据没被报告读取改动。
        self.assertEqual(len(self.store.node_list()), 2)

    def test_as_of_filter_is_separate(self):
        self.add("old", "旧时效", as_of="2026-01-01")
        self.add("new", "新时效", as_of="2026-11-01")
        rep = report.build_report(self.store, as_of="2026-10-01")
        self.assertEqual([n["key"] for n in rep["nodes"]], ["new"])
        rep2 = report.build_report(self.store, since="2026-10-01")
        # since 不按 as_of 过滤：两个节点的创建/更新在当下。
        self.assertEqual({n["key"] for n in rep2["nodes"]}, {"old", "new"})

    def test_confidence_in_report_and_validation(self):
        self.add("c", "带置信度", confidence=0.73)
        rep = report.build_report(self.store)
        self.assertEqual(rep["nodes"][0]["confidence"], 0.73)
        md = report.render_markdown(rep)
        self.assertIn("0.73", md)
        with self.assertRaises(KeyError):
            report.build_report(self.store, key="missing")
        with self.assertRaises(ValueError):
            report.build_report(self.store, since="2026-99-99")


if __name__ == "__main__":
    unittest.main()
