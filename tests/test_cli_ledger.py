# -*- coding: utf-8 -*-
"""0.6 CLI 验收（A1 / A18 / A20 / A25 及 JSON 契约）。"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import ROOT  # noqa: E402

from qmemory.core import cli  # noqa: E402
from qmemory.core.store import Store  # noqa: E402


class TestCLILedger(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tmp.cleanup)
        self.db = os.path.join(self.tmp.name, "proj", ".qmemory", "qMemory.db")

    def run_cli(self, *args, expect=0):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = cli.main(["--db", self.db, *args])
        self.assertEqual(rc, expect, "stdout=%s stderr=%s" % (out.getvalue(), err.getvalue()))
        return out.getvalue(), err.getvalue()

    def add_node(self, key, claim="判断", **kw):
        args = ["add", claim, "--key", key, "--as-of", "2026-12-20",
                "--falsified-by", "若出现反例则证伪"]
        if kw.get("confidence") is not None:
            args += ["--confidence", str(kw["confidence"])]
        out, _ = self.run_cli(*args)
        return key

    def test_add_confidence_json_envelope(self):
        out, err = self.run_cli(
            "add", "带置信度的判断", "--key", "a", "--as-of", "2026-12-20",
            "--falsified-by", "反例", "--confidence", "0.8", "--json")
        self.assertEqual(err, "")
        data = json.loads(out)
        self.assertTrue(data["ok"])
        self.assertEqual(data["data"]["node"]["confidence"], 0.8)
        self.assertIsNone(data["error"])
        # 缺必填：带 --json 返回稳定错误结构，且不写库。
        out2, _ = self.run_cli("add", "缺证伪条件", "--key", "b", "--json", expect=2)
        err_data = json.loads(out2)
        self.assertFalse(err_data["ok"])
        self.assertTrue(err_data["error"]["code"])

    def test_review_json_and_errors(self):
        self.add_node("a")
        aid = int(self.run_cli("assert", "add", "到期", "--due", "2026-12-01",
                               "--key", "a")[0].split("#")[1].split()[0])
        out, _ = self.run_cli(
            "review", "a", "--decision", "falsified", "--evidence", "反例",
            "--assert", str(aid), "--json")
        data = json.loads(out)
        self.assertTrue(data["ok"])
        self.assertEqual(data["data"]["verdict"], "falsified")
        self.assertEqual(data["data"]["review"]["assert_id"], aid)
        # 证据缺失：退出码 2，稳定错误 JSON，不产生新 review。
        before = len(json.loads(self.run_cli("review-queue", "--json")[0])["data"]["open_impacts"])
        out2, _ = self.run_cli(
            "review", "a", "--decision", "reopen", "--evidence", "坏数据", "--json", expect=2)
        self.assertEqual(json.loads(out2)["error"]["code"], "note_required")
        out3, _ = self.run_cli(
            "review", "missing", "--decision", "falsified", "--evidence", "x", "--json", expect=2)
        self.assertEqual(json.loads(out3)["error"]["code"], "unknown_key")
        self.assertEqual(
            len(json.loads(self.run_cli("review-queue", "--json")[0])["data"]["open_impacts"]),
            before)

    def test_get_and_full_show_confidence(self):
        self.add_node("a", confidence=0.75)
        out, _ = self.run_cli("get", "a")
        self.assertIn("0.75", out)
        full, _ = self.run_cli("get", "a", "--full", "--json")
        data = json.loads(full)
        self.assertEqual(data["node"]["confidence"], 0.75)
        self.assertIn("edges", data)
        self.assertIn("reviews", data)

    def test_review_queue_and_impact_cli(self):
        self.add_node("a")
        self.add_node("b")
        self.add_node("c")
        self.run_cli("link", "a", "b", "--rel", "supports")
        self.run_cli("link", "b", "c", "--rel", "applies")
        aid = int(self.run_cli("assert", "add", "到期", "--due", "2026-12-01",
                               "--key", "a")[0].split("#")[1].split()[0])
        q0 = json.loads(self.run_cli("review-queue", "--today", "2026-12-30", "--json")[0])["data"]
        self.assertEqual(q0["counts"]["due_asserts"], 1)
        self.assertIn("due_asserts", q0)
        rev = json.loads(self.run_cli(
            "review", "a", "--decision", "falsified", "--evidence", "反例",
            "--assert", str(aid), "--json")[0])["data"]
        self.assertEqual({x["target_key"] for x in rev["impacts"]}, {"b", "c"})
        q = json.loads(self.run_cli("review-queue", "--today", "2026-12-30", "--json")[0])["data"]
        self.assertEqual(q["counts"]["open_impacts"], 2)
        assert q["open_impacts"]
        imp = q["open_impacts"][0]
        out, _ = self.run_cli("impact", "resolve", str(imp["id"]), "--status", "ignored",
                              "--note", "人工判断", "--json")
        resolved = json.loads(out)["data"]
        self.assertEqual(resolved["status"], "ignored")
        open_rows = json.loads(self.run_cli("impact", "list", "--open", "--json")[0])["data"]
        self.assertEqual(len(open_rows), 1)
        all_rows = json.loads(self.run_cli("impact", "list", "--all", "--json")[0])["data"]
        self.assertEqual(len(all_rows), 2)

    def test_report_cli(self):
        self.add_node("a", confidence=0.7)
        self.run_cli("review", "a", "--decision", "supported", "--evidence", "完整证据")
        out, _ = self.run_cli("report", "--format", "json", "--key", "a")
        rep = json.loads(out)
        self.assertEqual(rep["schema"], "qmemory.report.v1")
        self.assertEqual(rep["nodes"][0]["confidence"], 0.7)
        self.assertEqual(rep["reviews"][0]["evidence"], "完整证据")
        md, _ = self.run_cli("report", "--format", "md", "--key", "a")
        self.assertIn("审计报告", md)
        self.assertIn("完整证据", md)
        red, _ = self.run_cli("report", "--format", "md", "--key", "a", "--redact")
        self.assertNotIn("完整证据", red)
        self.assertIn("[REDACTED]", red)

    def test_revise_flags_cli(self):
        self.add_node("a")
        aid = int(self.run_cli("assert", "add", "待复核", "--due", "2026-12-01",
                               "--key", "a")[0].split("#")[1].split()[0])
        out, _ = self.run_cli("revise", "a", "--new-claim", "A 新版", "--note", "修订", "--json")
        r = json.loads(out)["data"]
        self.assertEqual(r["asserts_migrated"], 1)
        new_key = r["new_key"]
        st = Store(self.db)
        try:
            a = st.assert_get(aid)
            self.assertEqual(a["key"], new_key)
            self.assertEqual(a["migrated_from"], "a")
        finally:
            st.close()
        # --new-proposition 才 void。
        self.add_node("b")
        aid2 = int(self.run_cli("assert", "add", "换命题待复核", "--due", "2026-12-01",
                                "--key", "b")[0].split("#")[1].split()[0])
        out2, _ = self.run_cli("revise", "b", "--new-claim", "B 完全不同",
                               "--new-proposition", "--json")
        r2 = json.loads(out2)["data"]
        self.assertEqual(r2["asserts_voided"], 1)
        st = Store(self.db)
        try:
            self.assertEqual(st.assert_get(aid2)["status"], "void")
        finally:
            st.close()

    def test_link_direction_confirmation_and_legacy_audit(self):
        self.add_node("a")
        self.add_node("b")
        out, _ = self.run_cli("link", "a", "b", "--rel", "supports")
        self.assertIn("确认方向", out)
        self.assertIn("支持", out)
        st = Store(self.db)
        try:
            self.assertEqual(st.edge_get("a", "b", "supports")["direction"], "forward")
            # 手工造一条 legacy 边，audit 应列出。
            st.edge_add("a", "b", "applies", direction="legacy")
        finally:
            st.close()
        audit_data = json.loads(self.run_cli("audit", "--json")[0])
        self.assertIn("legacy-edge-direction", {x[0] for x in audit_data["findings"]})
        # 重链后转 forward，audit 清单清掉。
        self.run_cli("link", "a", "b", "--rel", "applies")
        audit_data2 = json.loads(self.run_cli("audit", "--json")[0])
        self.assertNotIn("legacy-edge-direction", {x[0] for x in audit_data2["findings"]})

    def test_old_assert_judge_requires_evidence_for_keyed(self):
        self.add_node("a")
        aid = int(self.run_cli("assert", "add", "到期", "--due", "2026-12-01",
                               "--key", "a")[0].split("#")[1].split()[0])
        out, err = self.run_cli("assert", "judge", str(aid), "true", expect=2)
        self.assertIn("evidence", err)
        st = Store(self.db)
        try:
            self.assertEqual(st.node_get("a")["verdict"], "pending")
            self.assertEqual(st.assert_get(aid)["status"], "pending")
        finally:
            st.close()
        self.run_cli("assert", "judge", str(aid), "true", "--note", "证据")
        st = Store(self.db)
        try:
            self.assertEqual(st.node_get("a")["verdict"], "supported")
        finally:
            st.close()
        # 无 key 断言仍兼容。
        out, _ = self.run_cli("assert", "add", "无 key", "--due", "2026-12-01")
        kid = int(out.split("#")[1].split()[0])
        self.run_cli("assert", "judge", str(kid), "true")

    def test_archive_restore_delete_cli(self):
        self.add_node("a")
        out, _ = self.run_cli("archive", "a", "--reason", "过时", "--json")
        n = json.loads(out)["data"]
        self.assertEqual(n["stage"], "retired")
        self.assertEqual(n["archive_reason"], "过时")
        out2, _ = self.run_cli("search", "判断", "--json")
        self.assertEqual(json.loads(out2), [])
        out3, _ = self.run_cli("restore", "a", "--json")
        self.assertEqual(json.loads(out3)["data"]["stage"], "active")
        out4, _ = self.run_cli("delete", "a", "--json")
        self.assertEqual(json.loads(out4)["data"]["archive_reason"], "deleted")

    def test_trail_verify_and_tamper(self):
        self.add_node("a")
        out, _ = self.run_cli("trail", "verify", "--json")
        data = json.loads(out)["data"]
        self.assertTrue(data["ok"])
        self.assertGreaterEqual(data["n"], 1)
        log = os.path.join(os.path.dirname(self.db), "audit.log")
        self.assertTrue(os.path.exists(log))
        with open(log, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"ts": "x", "action": "tamper", "prev": "bad", "sha": "bad"}) + "\n")
        out2, _ = self.run_cli("trail", "verify", "--json", expect=1)
        self.assertFalse(json.loads(out2)["data"]["ok"])
        out3, _ = self.run_cli("trail", "tail", "-n", "3", "--json")
        self.assertTrue(json.loads(out3)["data"])


if __name__ == "__main__":
    unittest.main()
