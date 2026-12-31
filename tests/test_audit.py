# -*- coding: utf-8 -*-
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import TODAY, StoreCase  # noqa: E402

from qmemory.core import audit  # noqa: E402


def rules_of(result):
    return {r for r, _lvl, _d in result["findings"]}


class TestAudit(StoreCase):
    def test_strength_flat(self):
        for k in ("a", "b", "c"):
            self.add(k, "判断 " + k)
        for a, b in (("a", "b"), ("b", "c"), ("a", "c")):
            self.store.edge_add(a, b, "supports", strength=3.0)
        res = audit.run(self.store, today=TODAY)
        self.assertIn("strength-flat", rules_of(res))

    def _raw_orphan_edge(self):
        """模拟脏库：绕过 store 校验直接写一条端点不存在的边（QM-13 后库层会拦，只能 raw SQL）。"""
        self.store.conn.execute(
            "INSERT INTO edges(a,b,rel,kind4,direction,strength,weight,cross_validate,evidence,created_at,updated_at)"
            " VALUES ('a','ghost','supports','semantic','forward',3.0,0.6,1,'','x','x')")
        self.store.conn.commit()

    def test_orphan_edge(self):
        self.add("a", "A")
        self._raw_orphan_edge()
        res = audit.run(self.store, today=TODAY)
        self.assertIn("orphan-edge", rules_of(res))
        lv = {r: l for r, l, _d in res["findings"]}
        self.assertEqual(lv["orphan-edge"], "error")

    def test_missing_falsified(self):
        self.store.node_put("nofb", "没有证伪条件的判断", as_of="2026-12-20")
        res = audit.run(self.store, today=TODAY)
        self.assertIn("missing-falsified", rules_of(res))

    def test_escape_valve_exempt_from_missing_falsified(self):
        self.store.node_put("esc", "逃生阀写的判断", as_of=None, falsified_by=None, escape=True)
        res = audit.run(self.store, today=TODAY)
        self.assertNotIn("missing-falsified", rules_of(res))

    def test_stale_asof(self):
        self.add("old", "老判断", as_of="2026-01-01")
        res = audit.run(self.store, today=TODAY, ttl_days=90)
        self.assertIn("stale-asof", rules_of(res))

    def test_never_used_info(self):
        self.add("u", "未被用过的判断")
        res = audit.run(self.store, today=TODAY)
        self.assertIn("never-used", rules_of(res))

    def test_rules_consistent_and_idempotent(self):
        for k in ("a", "b", "c"):
            self.add(k, "判断 " + k)
        self.store.edge_add("a", "b", "supports", strength=3.0)
        self.store.edge_add("b", "c", "supports", strength=3.0)
        self.store.edge_add("a", "c", "supports", strength=3.0)
        r1 = audit.run(self.store, today=TODAY)
        r2 = audit.run(self.store, today=TODAY)
        self.assertEqual(r1["total"], r2["total"])
        open_f = self.store.finding_list(status="open")
        self.assertEqual(len(open_f), r2["total"])
        self.assertEqual(audit.summary(self.store)["open"], r2["total"])

    def test_fixed_after_change(self):
        self.add("a", "A")
        self._raw_orphan_edge()
        audit.run(self.store, today=TODAY)
        self.assertEqual(audit.summary(self.store)["by_level"]["error"], 1)
        self.store.edge_delete("a", "ghost")
        audit.run(self.store, today=TODAY)
        self.assertEqual(audit.summary(self.store)["by_level"]["error"], 0)
        fixed = self.store.finding_list(status="fixed")
        self.assertEqual(len(fixed), 1)

    def test_every_metric_has_formula(self):
        res = audit.run(self.store, today=TODAY)
        self.assertNotIn("missing-formula", rules_of(res))

    def test_rule_catalog(self):
        names = {r for r, _lvl, _d in audit.RULES}
        self.assertIn("strength-flat", names)
        self.assertIn("missing-formula", names)
        self.assertEqual(len(audit.RULES), 13)      # 0.6 加 legacy-edge-direction


if __name__ == "__main__":
    unittest.main()
