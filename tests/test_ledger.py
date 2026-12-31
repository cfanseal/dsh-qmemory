# -*- coding: utf-8 -*-
"""0.6 判断台账核心验收（A1–A6、A13–A21、A23–A25）。"""
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import TODAY, StoreCase  # noqa: E402

from qmemory.core import audit, graph, impact, report, review, revise, score, verify  # noqa: E402
from qmemory.core.store import SCHEMA_VERSION, SchemaUpgradeRequired, Store  # noqa: E402


class TestSchemaV3(unittest.TestCase):
    def _make_v2(self, path: str) -> None:
        conn = sqlite3.connect(path)
        conn.executescript(
            """
            CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
            INSERT INTO meta(key, value) VALUES('schema_version', '2');
            CREATE TABLE nodes(
                id INTEGER PRIMARY KEY AUTOINCREMENT, key TEXT NOT NULL UNIQUE,
                kind TEXT NOT NULL DEFAULT 'judgment', scope TEXT NOT NULL DEFAULT 'default',
                title TEXT, claim TEXT NOT NULL, body TEXT, trigger TEXT,
                tags TEXT NOT NULL DEFAULT '', entities TEXT NOT NULL DEFAULT '',
                stage TEXT NOT NULL DEFAULT 'active', as_of TEXT, falsified_by TEXT,
                verdict TEXT NOT NULL DEFAULT 'pending', hits INTEGER NOT NULL DEFAULT 0,
                shown INTEGER NOT NULL DEFAULT 0, rejected INTEGER NOT NULL DEFAULT 0,
                last_used TEXT, revise_count INTEGER NOT NULL DEFAULT 0,
                supersedes TEXT, superseded_by TEXT, origin TEXT,
                escape_flag INTEGER NOT NULL DEFAULT 0, brightness REAL NOT NULL DEFAULT 0,
                stars INTEGER NOT NULL DEFAULT 1, degree INTEGER NOT NULL DEFAULT 0,
                created_at TEXT, updated_at TEXT
            );
            CREATE TABLE edges(
                id INTEGER PRIMARY KEY AUTOINCREMENT, a TEXT NOT NULL, b TEXT NOT NULL,
                rel TEXT NOT NULL, kind4 TEXT NOT NULL DEFAULT 'semantic',
                strength REAL NOT NULL DEFAULT 3.0, weight REAL NOT NULL DEFAULT 0,
                cross_validate INTEGER NOT NULL DEFAULT 1, evidence TEXT NOT NULL DEFAULT '',
                created_at TEXT, updated_at TEXT, UNIQUE(a, b, rel)
            );
            CREATE TABLE asserts(
                id INTEGER PRIMARY KEY AUTOINCREMENT, group_name TEXT NOT NULL DEFAULT 'default',
                text TEXT NOT NULL, key TEXT, due TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending', note TEXT NOT NULL DEFAULT '',
                judged_at TEXT, created_at TEXT
            );
            INSERT INTO nodes(key, claim, as_of, falsified_by, verdict) VALUES('old.node', '旧判断', '2026-01-01', '反例', 'pending');
            INSERT INTO edges(a, b, rel) VALUES('old.node', 'old.node2', 'supports');
            INSERT INTO asserts(text, key, due) VALUES('旧断言', 'old.node', '2026-12-01');
            """
        )
        conn.commit()
        conn.close()

    def test_v2_readonly_raises_clear_error_and_migrates(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "q.db")
            self._make_v2(p)
            with self.assertRaises(SchemaUpgradeRequired) as cm:
                Store(p, readonly=True)
            self.assertIn("schema=2", str(cm.exception))
            self.assertNotIn("no such column", str(cm.exception).lower())

            st = Store(p)
            self.assertEqual(st.schema_version(), SCHEMA_VERSION)
            n = st.node_get("old.node")
            self.assertIsNotNone(n)
            self.assertEqual(n["verdict"], "pending")
            self.assertAlmostEqual(n["confidence"], 0.5)
            e = st.edge_get("old.node", "old.node2", "supports")
            self.assertEqual(e["direction"], "legacy")
            a = st.assert_get(1)
            self.assertIsNone(a["migrated_from"])
            st.close()

            # 写连接迁移前已备份；备份不是空的。
            backups = list(Path(d, "backups").glob("*.db"))
            self.assertTrue(backups, "迁移前必须备份")
            self.assertGreater(backups[0].stat().st_size, 0)
            # 迁移后可只读打开。
            ro = Store(p, readonly=True)
            self.assertEqual(ro.node_get("old.node")["claim"], "旧判断")
            ro.close()

    def test_new_tables_and_columns(self):
        with Store(":memory:") as st:
            cols = {r[1] for r in st.conn.execute("PRAGMA table_info(nodes)")}
            self.assertIn("confidence", cols)
            ecols = {r[1] for r in st.conn.execute("PRAGMA table_info(edges)")}
            self.assertIn("direction", ecols)
            acols = {r[1] for r in st.conn.execute("PRAGMA table_info(asserts)")}
            self.assertIn("migrated_from", acols)
            self.assertEqual(st.schema_version(), SCHEMA_VERSION)
            with self.assertRaises(ValueError):
                st.node_put("bad", "x", confidence=1.5)


class TestReview(StoreCase):
    def setUp(self):
        super().setUp()
        self.add("a", "A 判断")
        self.add("b", "B 判断")
        self.add("c", "C 判断")
        self.store.edge_add("a", "b", "supports")
        self.store.edge_add("b", "c", "applies")
        self.aid = self.store.assert_add("A 的断言", "2026-12-01", key="a")

    def test_falsified_atomic_and_impacts(self):
        n_reviews = len(review.review_list(self.store))
        res = review.apply_review(
            self.store, "a", "falsified", evidence="反例出现", assert_id=self.aid,
            note="按证伪条件", actor="user", requested_by="user")
        self.assertFalse(res["duplicate"])
        self.assertEqual(res["review"]["assert_id"], self.aid)
        self.assertEqual(self.store.assert_get(self.aid)["status"], "false")
        self.assertEqual(self.store.node_get("a")["verdict"], "falsified")
        self.assertEqual(len(review.review_list(self.store)), n_reviews + 1)
        targets = {x["target_key"] for x in res["impacts"]}
        self.assertEqual(targets, {"b", "c"})
        self.assertEqual(self.store.node_get("b")["verdict"], "pending")
        self.assertEqual(impact.open_count(self.store), 2)
        paths = {x["target_key"]: x["path"] for x in res["impacts"]}
        self.assertEqual(paths["b"][0]["rel"], "supports")
        self.assertEqual(paths["c"][0]["from"], "a")
        self.assertEqual(paths["c"][1]["from"], "b")
        self.assertEqual(len(paths["c"]), 2)

    def test_evidence_required_and_unknown_key(self):
        with self.assertRaises(review.ReviewError) as cm:
            review.apply_review(self.store, "a", "supported", evidence="")
        self.assertEqual(cm.exception.code, "evidence_required")
        with self.assertRaises(review.ReviewError) as cm:
            review.apply_review(self.store, "nope", "falsified", evidence="x")
        self.assertEqual(cm.exception.code, "unknown_key")
        with self.assertRaises(review.ReviewError) as cm:
            review.apply_review(self.store, "a", "inconclusive", evidence="x")
        self.assertEqual(cm.exception.code, "due_required")

    def test_assert_boundaries(self):
        b_aid = self.store.assert_add("B 的断言", "2026-12-01", key="b")
        with self.assertRaises(review.ReviewError) as cm:
            review.apply_review(self.store, "a", "falsified", evidence="x", assert_id=b_aid)
        self.assertEqual(cm.exception.code, "assert_key_mismatch")
        self.assertEqual(self.store.assert_get(b_aid)["status"], "pending")
        self.assertEqual(self.store.node_get("a")["verdict"], "pending")
        self.assertEqual(len(review.review_list(self.store)), 0)
        with self.assertRaises(review.ReviewError) as cm:
            review.apply_review(self.store, "a", "falsified", evidence="x", assert_id=999)
        self.assertEqual(cm.exception.code, "assert_not_found")

        # 空 key 断言在同一事务里绑定到本次 key。
        keyless = self.store.assert_add("无 key 断言", "2026-12-01")
        review.apply_review(self.store, "a", "supported", evidence="有证据", assert_id=keyless)
        self.assertEqual(self.store.assert_get(keyless)["key"], "a")
        self.assertEqual(self.store.assert_get(keyless)["status"], "true")

        with self.assertRaises(review.ReviewError) as cm:
            review.apply_review(self.store, "a", "void", evidence="x")
        self.assertEqual(cm.exception.code, "assert_not_found")

    def test_transaction_rollback(self):
        before_reviews = len(review.review_list(self.store))
        before_impacts = impact.open_count(self.store)
        with mock.patch.object(impact, "propagate", side_effect=RuntimeError("boom")):
            with self.assertRaises(RuntimeError):
                review.apply_review(self.store, "a", "falsified", evidence="x",
                                    assert_id=self.aid)
        self.assertEqual(self.store.assert_get(self.aid)["status"], "pending")
        self.assertEqual(self.store.node_get("a")["verdict"], "pending")
        self.assertEqual(len(review.review_list(self.store)), before_reviews)
        self.assertEqual(impact.open_count(self.store), before_impacts)

    def test_request_id_idempotent(self):
        r1 = review.apply_review(self.store, "a", "supported", evidence="e", request_id="req-1")
        r2 = review.apply_review(self.store, "a", "supported", evidence="e", request_id="req-1")
        self.assertTrue(r2["duplicate"])
        self.assertEqual(r1["review"]["id"], r2["review"]["id"])
        self.assertEqual(len(review.review_list(self.store)), 1)
        # 空串不是幂等键。
        review.apply_review(self.store, "a", "supported", evidence="e", request_id="")
        review.apply_review(self.store, "a", "supported", evidence="e", request_id="   ")
        self.assertEqual(len(review.review_list(self.store)), 3)
        rows = review.review_list(self.store)
        self.assertEqual(sum(1 for r in rows if r["request_id"] is None), 2)
        self.assertEqual(sum(1 for r in rows if r["request_id"] == "req-1"), 1)

    def test_reopen_and_impacts(self):
        res = review.apply_review(self.store, "a", "falsified", evidence="反例",
                                  assert_id=self.aid)
        self.assertEqual(self.store.node_get("a")["verdict"], "falsified")
        with self.assertRaises(review.ReviewError) as cm:
            review.apply_review(self.store, "a", "supported", evidence="想翻案")
        self.assertEqual(cm.exception.code, "invalid_transition")
        with self.assertRaises(review.ReviewError) as cm:
            review.apply_review(self.store, "a", "reopen", evidence="只有证据")
        self.assertEqual(cm.exception.code, "note_required")
        rr = review.apply_review(self.store, "a", "reopen", evidence="原证据是坏数据",
                                  note="重新复核", assert_id=self.aid)
        self.assertEqual(self.store.node_get("a")["verdict"], "pending")
        self.assertEqual(self.store.assert_get(self.aid)["status"], "pending")
        self.assertIn("reopen closed impacts", rr["review"]["note"])
        # 之前 falsified 产生的下游影响被收口，历史行保留。
        rows = impact.list_impacts(self.store, open_only=False)
        self.assertTrue(all(x["status"] != "open" for x in rows))
        self.assertTrue(any(x["resolved_by"] == "reopen:%s" % rr["review"]["id"] for x in rows))
        # revise 产生的影响不因 reopen 被关闭。
        self.store.node_update("b", stage="active")
        self.store.edge_add("a", "c", "migrates")
        impact.propagate(self.store, "a", "revised", "revise:a->a.v2")
        review.apply_review(self.store, "a", "falsified", evidence="再证伪", assert_id=self.aid)
        rr2 = review.apply_review(self.store, "a", "reopen", evidence="再次坏数据",
                                  note="再重开", assert_id=self.aid)
        open_rows = impact.list_impacts(self.store, open_only=True)
        self.assertTrue(any(x["reason"] == "revised" for x in open_rows))
        self.assertFalse(any(x["reason"] in ("falsified", "contradicted") for x in open_rows))
        self.assertGreater(rr2["impacts_closed"], 0)

    def test_reopen_without_assert_resets_false_asserts(self):
        aid2 = self.store.assert_add("A 的第二条断言", "2026-12-02", key="a")
        review.apply_review(self.store, "a", "falsified", evidence="反例 1",
                            assert_id=self.aid)
        # 直接制造第二条 false 断言，覆盖“同一节点可能有多条 false”的边界。
        self.store.conn.execute(
            "UPDATE asserts SET status='false', judged_at=? WHERE id=?",
            ("2026-12-21 10:00:00", aid2))
        self.store.conn.commit()
        self.assertEqual(self.store.assert_get(self.aid)["status"], "false")
        self.assertEqual(self.store.assert_get(aid2)["status"], "false")
        before = len(review.review_list(self.store, key="a"))

        # QM-76：不指定 assert，节点回 pending，已判 false 的断言也必须回 pending。
        rr = review.apply_review(self.store, "a", "reopen", evidence="复核后重开",
                                 note="不带 assert 的 reopen")

        self.assertEqual(self.store.node_get("a")["verdict"], "pending")
        self.assertEqual(self.store.assert_get(self.aid)["status"], "pending")
        self.assertEqual(self.store.assert_get(aid2)["status"], "pending")
        self.assertIsNone(self.store.assert_get(self.aid)["judged_at"])
        self.assertIsNone(self.store.assert_get(aid2)["judged_at"])
        self.assertEqual(rr["asserts_reopened"], 2)
        # 历史 review 不可变，仍保留；新增一条 reopen 记录。
        self.assertEqual(len(review.review_list(self.store, key="a")), before + 1)
        self.assertEqual(review.review_list(self.store, key="a")[0]["decision"], "reopen")

    def test_target_review_closes_incoming_and_keeps_on_inconclusive(self):
        self.store.node_put("x", "X 判断", as_of="2026-12-20", falsified_by="反例")
        self.store.edge_add("x", "a", "supports")
        review.apply_review(self.store, "x", "falsified", evidence="X 被证伪")
        open_a = impact.list_impacts(self.store, open_only=True, target="a")
        self.assertEqual(len(open_a), 1)
        review.apply_review(self.store, "a", "inconclusive", evidence="还不够", due_after="2027-01-15")
        self.assertEqual(len(impact.list_impacts(self.store, open_only=True, target="a")), 1)
        review.apply_review(self.store, "a", "supported", evidence="最终支持")
        self.assertEqual(len(impact.list_impacts(self.store, open_only=True, target="a")), 0)
        self.assertEqual(len(impact.list_impacts(self.store, open_only=False, target="a")), 1)

    def test_superseded_rejected_and_void(self):
        self.store.node_update("a", stage="superseded")
        with self.assertRaises(review.ReviewError) as cm:
            review.apply_review(self.store, "a", "supported", evidence="x")
        self.assertEqual(cm.exception.code, "invalid_stage")
        # void 不改 verdict，但作废断言。
        self.store.node_update("a", stage="active")
        review.apply_review(self.store, "a", "void", assert_id=self.aid, note="断言不适用")
        self.assertEqual(self.store.assert_get(self.aid)["status"], "void")
        self.assertEqual(self.store.node_get("a")["verdict"], "pending")
        self.assertIsNotNone(self.store.assert_get(self.aid)["judged_at"])

    def test_confidence_and_actor(self):
        res = review.apply_review(
            self.store, "a", "supported", evidence="证据",
            actor="user", requested_by="model", confidence_after=0.8)
        self.assertEqual(self.store.node_get("a")["confidence"], 0.8)
        self.assertEqual(res["review"]["actor"], "user")
        self.assertEqual(res["review"]["requested_by"], "model")

    def test_old_judge_routes_through_review(self):
        # keyed 断言：旧 true 无证据现在会被拒绝。
        with self.assertRaises(review.ReviewError):
            verify.judge_assertion(self.store, self.aid, "true")
        row = verify.judge_assertion(self.store, self.aid, "false", note="反例")
        self.assertEqual(row["status"], "false")
        self.assertEqual(self.store.node_get("a")["verdict"], "falsified")
        rv = review.review_list(self.store)[0]
        self.assertEqual(rv["actor"], "cli")
        # keyless 仍保持旧行为。
        keyless = self.store.assert_add("不关联断言", "2026-12-01")
        verify.judge_assertion(self.store, keyless, "true")
        self.assertEqual(self.store.assert_get(keyless)["status"], "true")


class TestScheduling(StoreCase):
    def test_due_after_does_not_rewrite_assert_due(self):
        self.add("a", "A")
        aid = self.store.assert_add("到期断言", "2026-12-01", key="a")
        review.apply_review(self.store, "a", "inconclusive", evidence="证据不够",
                            due_after="2027-01-15", assert_id=aid)
        self.assertEqual(self.store.assert_get(aid)["due"], "2026-12-01")
        self.assertEqual(self.store.assert_get(aid)["status"], "pending")
        self.assertEqual(verify.due_assertions(self.store, "2026-12-30"), [])
        self.assertEqual(len(verify.due_assertions(self.store, "2027-01-15")), 1)
        # 第二次更晚的延期覆盖排期（latest due_after）。
        review.apply_review(self.store, "a", "deferred", note="再等",
                            due_after="2027-02-01", assert_id=aid)
        self.assertEqual(verify.due_assertions(self.store, "2027-01-20"), [])
        self.assertEqual(len(verify.due_assertions(self.store, "2027-02-01")), 1)
        self.assertEqual(self.store.assert_get(aid)["due"], "2026-12-01")

    def test_stale_node_can_defer_without_assert(self):
        self.add("old", "老判断", as_of="2026-01-01")
        before = len(self.store.assert_list())
        review.apply_review(self.store, "old", "deferred", due_after="2027-02-01",
                            note="再等一个月")
        self.assertEqual(len(self.store.assert_list()), before, "不应偷偷建 assert")
        self.assertEqual(verify.stale_nodes(self.store, "2027-01-15", 90), [])
        q = review.review_queue(self.store, "2027-01-15")
        self.assertNotIn("old", {n["key"] for n in q["stale_nodes"]})
        q2 = review.review_queue(self.store, "2027-02-02")
        self.assertIn("old", {n["key"] for n in q2["stale_nodes"]})

    def test_two_layer_schedule(self):
        self.add("a", "A", as_of="2026-01-01")
        aid = self.store.assert_add("到期断言", "2026-12-01", key="a")
        review.apply_review(self.store, "a", "deferred", due_after="2027-02-01",
                            note="节点级延期")
        review.apply_review(self.store, "a", "deferred", due_after="2027-03-01",
                            note="断言级延期", assert_id=aid)
        self.assertEqual(review.latest_key_due_after(self.store, "a"), "2027-02-01")
        self.assertEqual(review.latest_assert_due_after(self.store, aid), "2027-03-01")
        self.assertEqual(review.effective_due(self.store, self.store.assert_get(aid)), "2027-03-01")
        self.assertEqual(verify.due_assertions(self.store, "2027-02-15"), [])
        self.assertEqual(verify.stale_nodes(self.store, "2027-02-15", 90), [])
        self.assertEqual(len(verify.due_assertions(self.store, "2027-03-01")), 1)
        self.assertEqual(len(verify.stale_nodes(self.store, "2027-03-01", 90)), 1)

    def test_queue_orphaned_assert(self):
        self.add("a", "A")
        aid = self.store.assert_add("孤儿", "2026-12-01", key="a")
        # revise 默认迁移，不应成为孤儿；手工把节点标记为 superseded 模拟异常。
        revise.revise(self.store, "a", new_claim="A2", new_proposition=True)
        self.assertEqual(self.store.assert_get(aid)["status"], "void")
        # 直接造一个 pending 断言指向 superseded 节点，验证队列兜底。
        a = self.store.node_get("a")
        self.store.conn.execute(
            "INSERT INTO asserts(text, key, due, status) VALUES(?,?,?,'pending')",
            ("异常孤儿", a["key"], "2026-12-01"))
        self.store.conn.commit()
        q = review.review_queue(self.store, "2026-12-30")
        self.assertGreaterEqual(len(q["orphaned_asserts"]), 1)

    def test_queue_priority_counts(self):
        self.add("a", "A")
        self.store.edge_add("a", "b", "supports") if self.store.node_get("b") else None
        aid = self.store.assert_add("到期", "2026-12-01", key="a")
        q = review.review_queue(self.store, "2026-12-30")
        self.assertEqual(q["priority"][0], "open_impacts")
        self.assertEqual(q["counts"]["total"],
                         sum(q["counts"][k] for k in q["priority"]))
        self.assertEqual(len(q["due_asserts"]), 1)
        review.apply_review(self.store, "a", "supported", evidence="证据", assert_id=aid)
        self.assertEqual(self.store.assert_get(aid)["status"], "true")


class TestImpact(StoreCase):
    def test_whitelist_direction_depth_and_contradiction(self):
        for k in ("s", "b", "c", "d", "legacy", "rel", "contra", "x"):
            self.add(k, "节点 " + k)
        self.store.edge_add("s", "b", "supports")
        self.store.edge_add("b", "c", "applies")
        self.store.edge_add("c", "d", "migrates")
        self.store.edge_add("s", "legacy", "supports", direction="legacy")
        self.store.edge_add("s", "rel", "relates")
        self.store.edge_add("s", "contra", "contradicts")
        self.store.edge_add("s", "x", "supports")
        self.store.node_update("x", stage="superseded")
        rows = impact.propagate(self.store, "s", "falsified", "review:1")
        by_target = {r["target_key"]: r for r in rows}
        self.assertEqual(set(by_target), {"b", "c", "contra"})
        self.assertNotIn("d", by_target)
        self.assertEqual(by_target["b"]["reason"], "falsified")
        self.assertEqual(by_target["c"]["reason"], "falsified")
        self.assertEqual(by_target["c"]["depth"], 2)
        self.assertEqual(by_target["contra"]["reason"], "contradicted")
        self.assertEqual(by_target["contra"]["depth"], 1)
        # 方向：从 b 出发不应反向影响 s。
        rows2 = impact.propagate(self.store, "b", "falsified", "review:2")
        self.assertNotIn("s", {r["target_key"] for r in rows2})

    def test_fp_dedup_and_reopen(self):
        self.add("s", "S")
        self.add("t", "T")
        self.store.edge_add("s", "t", "supports")
        r1 = impact.propagate(self.store, "s", "falsified", "review:1")
        r2 = impact.propagate(self.store, "s", "falsified", "review:2")
        self.assertEqual(len(r1), 1)
        self.assertEqual(len(r2), 1)
        self.assertEqual(r2[0]["id"], r1[0]["id"])
        self.assertFalse(r2[0]["created"])
        self.assertEqual(impact.open_count(self.store), 1)
        fp1 = impact.fingerprint("s", "t", "falsified")
        self.assertEqual(fp1, impact.fingerprint("s", "t", "falsified"))
        self.assertNotIn("review:1", fp1)
        impact.close_for_source(self.store, "s", resolved_by="reopen:1")
        r3 = impact.propagate(self.store, "s", "falsified", "review:3")
        self.assertTrue(r3[0]["created"])
        self.assertNotEqual(r3[0]["id"], r1[0]["id"])
        self.assertEqual(impact.open_count(self.store), 1)
        allrows = impact.list_impacts(self.store, open_only=False)
        self.assertEqual(len(allrows), 2)

    def test_reopen_only_closes_falsified_and_contradicted(self):
        self.add("s", "S")
        self.add("t", "T")
        self.add("u", "U")
        self.store.edge_add("s", "t", "supports")
        self.store.edge_add("s", "u", "contradicts")
        impact.propagate(self.store, "s", "falsified", "review:1")
        impact.propagate(self.store, "s", "revised", "revise:s->s.v2")
        n = impact.close_for_source(self.store, "s", resolved_by="reopen:1")
        self.assertEqual(n, 2)
        self.assertEqual(impact.open_count(self.store), 1)
        self.assertEqual(impact.list_impacts(self.store, open_only=True)[0]["reason"], "revised")

    def test_legacy_edge_audit_and_relink(self):
        self.add("a", "A")
        self.add("b", "B")
        self.store.edge_add("a", "b", "supports", direction="legacy")
        res = audit.run(self.store)
        self.assertIn("legacy-edge-direction", {r for r, _l, _d in res["findings"]})
        self.assertEqual(impact.propagate(self.store, "a", "falsified", "review:1"), [])
        # 重链存量边：upsert 要更新 direction。
        self.store.edge_add("a", "b", "supports")
        self.assertEqual(self.store.edge_get("a", "b", "supports")["direction"], "forward")
        res2 = audit.run(self.store)
        self.assertNotIn("legacy-edge-direction", {r for r, _l, _d in res2["findings"]})
        self.assertEqual(len(impact.propagate(self.store, "a", "falsified", "review:2")), 1)


class TestReviseLedger(StoreCase):
    def test_default_migrates_pending_asserts(self):
        self.add("a", "A")
        aid_pending = self.store.assert_add("待复核", "2026-12-01", key="a")
        aid_true = self.store.assert_add("已判真", "2026-12-01", key="a")
        self.store.assert_judge(aid_true, "true", note="旧证据")
        self.add("t", "下游")
        self.store.edge_add("a", "t", "supports")
        r = revise.revise(self.store, "a", new_claim="A 修订版", note="新证据")
        self.assertEqual(r["asserts_migrated"], 1)
        self.assertEqual(r["asserts_voided"], 0)
        new_key = r["new_key"]
        a = self.store.assert_get(aid_pending)
        self.assertEqual(a["key"], new_key)
        self.assertEqual(a["migrated_from"], "a")
        self.assertEqual(a["due"], "2026-12-01")
        self.assertEqual(a["status"], "pending")
        self.assertEqual(self.store.assert_get(aid_true)["status"], "true")
        self.assertEqual(self.store.assert_get(aid_true)["key"], "a")
        self.assertEqual(self.store.node_get("a")["stage"], "superseded")
        self.assertEqual(self.store.node_get(new_key)["stage"], "active")
        self.assertEqual(r["impacts"][0]["target_key"], "t")
        self.assertEqual(r["impacts"][0]["reason"], "revised")

    def test_new_proposition_voids_pending(self):
        self.add("a", "A")
        aid_pending = self.store.assert_add("待复核", "2026-12-01", key="a")
        aid_false = self.store.assert_add("已证伪", "2026-12-01", key="a")
        self.store.assert_judge(aid_false, "false", note="旧反例")
        r = revise.revise(self.store, "a", new_claim="完全不同的命题",
                          new_proposition=True, note="换命题")
        self.assertEqual(r["asserts_voided"], 1)
        self.assertEqual(r["asserts_migrated"], 0)
        self.assertEqual(self.store.assert_get(aid_pending)["status"], "void")
        self.assertEqual(self.store.assert_get(aid_pending)["due"], "2026-12-01")
        self.assertEqual(self.store.assert_get(aid_false)["status"], "false")
        self.assertEqual(self.store.assert_get(aid_false)["key"], "a")

    def test_note_only_does_not_touch_asserts(self):
        self.add("a", "A")
        aid = self.store.assert_add("待复核", "2026-12-01", key="a")
        r = revise.revise(self.store, "a", note="补充说明")
        self.assertIsNone(r["new_key"])
        self.assertEqual(self.store.assert_get(aid)["key"], "a")
        self.assertEqual(self.store.assert_get(aid)["status"], "pending")


class TestMetricsAndConfidence(StoreCase):
    def test_confidence_does_not_change_brightness(self):
        self.add("x", "相同判断", confidence=0.1)
        self.add("y", "相同判断", confidence=0.9)
        graph.refresh(self.store, today=TODAY)
        x = self.store.node_get("x")
        y = self.store.node_get("y")
        self.assertEqual(x["brightness"], y["brightness"])
        self.assertNotEqual(x["confidence"], y["confidence"])

    def test_new_metrics(self):
        self.add("a", "A")
        self.add("b", "B", falsified_by="", as_of="")
        self.add("c", "C", verdict="supported")
        aid = self.store.assert_add("到期", "2026-12-01", key="a")
        self.store.assert_judge(aid, "true", note="证据")
        self.store.conn.execute(
            "UPDATE asserts SET judged_at='2026-11-30T10:00:00' WHERE id=?", (aid,))
        self.store.conn.commit()
        self.store.edge_add("a", "c", "supports")
        impact.propagate(self.store, "a", "falsified", "review:1")
        self.store.conn.execute(
            "UPDATE impacts SET status='ignored' WHERE reason='falsified'")
        self.store.conn.execute(
            "INSERT INTO impacts(source_key,target_key,reason,source_ref,depth,path,status,created_at,fp)"
            " VALUES('a','c','falsified','x',1,'[]','open','2026-12-30',?)",
            (impact.fingerprint("a", "c", "other"),))
        self.store.conn.commit()
        m = score.metrics(self.store, today=TODAY)
        self.assertAlmostEqual(m["falsifier_coverage"], 2 / 3, 6)
        self.assertEqual(m["review_on_time_rate"], 1.0)
        self.assertEqual(m["open_impact_count"], 1)
        self.assertGreaterEqual(m["overdue_review_count"], 1)
        rep = score.report(self.store, today=TODAY)
        self.assertIn("review_on_time_rate", rep["metrics"])
        self.assertIn("open_impact_count", rep["metrics"])
        self.assertTrue(rep["metrics"]["open_impact_count"]["formula"])

    def test_on_time_uses_original_due(self):
        self.add("a", "A")
        aid = self.store.assert_add("晚判", "2026-01-01", key="a")
        self.store.assert_judge(aid, "true", note="证据")
        m = score.metrics(self.store, today=TODAY)
        self.assertEqual(m["review_on_time_rate"], 0.0)
        self.assertEqual(self.store.assert_get(aid)["due"], "2026-01-01")


if __name__ == "__main__":
    unittest.main()
