# -*- coding: utf-8 -*-
"""0.10 投研/学习证据层：sources / evidence / batch ingest / report。"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import TODAY, StoreCase  # noqa: E402

from qmemory.core import bundle, cli, ingest, report  # noqa: E402
from qmemory.core.store import Store  # noqa: E402


class TestSourcesEvidence(StoreCase):
    def test_schema_v5_tables(self):
        tables = {r[0] for r in self.store.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        self.assertIn("sources", tables)
        self.assertIn("evidence", tables)
        self.assertEqual(self.store.schema_version(), "5")

    def test_source_add_idempotent_and_validation(self):
        sid, created = self.store.source_add(
            title="2025 年报", kind="filing", publisher="公司公告",
            url="https://example.com/2025.pdf", published_at="2025-03-31",
            grade="A", tags="公司,年报", content="原始公告正文")
        self.assertTrue(created)
        sid2, created2 = self.store.source_add(
            title="2025 年报", kind="filing", publisher="公司公告",
            url="https://example.com/2025.pdf", published_at="2025-03-31",
            grade="A", tags="公司,年报", content="原始公告正文")
        self.assertFalse(created2)
        self.assertEqual(sid, sid2)
        self.assertEqual(self.store.source_get(sid)["title"], "2025 年报")
        self.assertEqual(self.store.source_find(url="https://example.com/2025.pdf")["id"], sid)
        self.assertEqual(self.store.source_list(kind="filing")[0]["grade"], "A")
        self.assertEqual(self.store.counts()["sources"], 1)
        with self.assertRaises(ValueError):
            self.store.source_add(title="x", kind="nope")
        with self.assertRaises(ValueError):
            self.store.source_add(title="x", grade="Z")
        with self.assertRaises(ValueError):
            self.store.source_add(title="x", published_at="2026-99-99")

    def test_evidence_add_idempotent_and_validation(self):
        self.add("a", "A 判断")
        self.add("b", "B 判断")
        sid, _ = self.store.source_add(title="公告", kind="filing", grade="A", content="正文")
        eid, created = self.store.evidence_add(
            "a", sid, stance="supports", quote="公告原文", locator="p.3", weight=0.8)
        self.assertTrue(created)
        eid2, created2 = self.store.evidence_add(
            "a", sid, stance="supports", quote="公告原文", locator="p.3", weight=0.8)
        self.assertFalse(created2)
        self.assertEqual(eid, eid2)
        rows = self.store.evidence_list(node_key="a")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["source_title"], "公告")
        self.assertEqual(rows[0]["source_grade"], "A")
        self.assertEqual(self.store.evidence_get(eid)["stance"], "supports")
        with self.assertRaises(KeyError):
            self.store.evidence_add("missing", sid)
        with self.assertRaises(KeyError):
            self.store.evidence_add("a", 9999)
        with self.assertRaises(ValueError):
            self.store.evidence_add("a", sid, stance="maybe")
        with self.assertRaises(ValueError):
            self.store.evidence_add("a", sid, weight=1.5)

    def test_ingest_jsonl(self):
        self.add("a", "A 判断")
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "records.jsonl")
            lines = [
                {"type": "source", "title": "公告 A", "kind": "filing", "grade": "A",
                 "url": "https://example.com/a", "content": "公告正文"},
                {"type": "evidence", "node": "a", "source_url": "https://example.com/a",
                 "stance": "supports", "quote": "关键句", "locator": "p.1"},
                {"type": "evidence", "node": "missing", "source_url": "https://example.com/a",
                 "stance": "supports"},
                {"type": "source", "title": ""},
                {"type": "nope"},
            ]
            Path(p).write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in lines) + "\n",
                               encoding="utf-8")
            r = ingest.import_jsonl(self.store, p)
            self.assertEqual(r["sources_created"], 1)
            self.assertEqual(r["evidence_created"], 1)
            self.assertEqual(r["errors"], 3)
            self.assertEqual(len(r["error_detail"]), 3)
            r2 = ingest.import_jsonl(self.store, p)
            self.assertEqual(r2["sources_created"], 0)
            self.assertEqual(r2["evidence_created"], 0)
            self.assertEqual(r2["sources_existing"], 1)
            self.assertEqual(r2["evidence_existing"], 1)

    def test_report_sources_evidence_and_redact(self):
        self.add("a", "A 判断")
        self.add("b", "B 判断")
        s1, _ = self.store.source_add(title="公告 A", kind="filing", grade="A",
                                      content="敏感公告正文")
        s2, _ = self.store.source_add(title="公告 B", kind="filing", grade="A",
                                      content="B 正文")
        self.store.evidence_add("a", s1, stance="supports", quote="敏感引用")
        self.store.evidence_add("b", s2, stance="supports", quote="B 引用")
        rep = report.build_report(self.store, key="a")
        self.assertEqual([e["node_key"] for e in rep["evidence"]], ["a"])
        self.assertEqual([s["title"] for s in rep["sources"]], ["公告 A"])
        self.assertEqual(rep["evidence"][0]["quote"], "敏感引用")
        md = report.render_markdown(rep)
        self.assertIn("来源（sources）", md)
        self.assertIn("证据（evidence）", md)
        self.assertIn("敏感引用", md)
        red = report.build_report(self.store, key="a", redact=True)
        self.assertEqual(red["evidence"][0]["quote"], "[REDACTED]")
        self.assertEqual(red["sources"][0]["content"], "[REDACTED]")
        self.assertNotIn("敏感引用", report.render_markdown(red))

    def test_bundle_roundtrip_sources_evidence(self):
        self.add("a", "A")
        sid, _ = self.store.source_add(title="来源", kind="news", content="body")
        self.store.evidence_add("a", sid, quote="q")
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "b.json")
            bundle.export_bundle(self.store, p)
            st2 = Store(":memory:")
            try:
                bundle.import_bundle(st2, p)
                self.assertEqual(st2.counts()["sources"], 1)
                self.assertEqual(st2.counts()["evidence"], 1)
                self.assertEqual(st2.evidence_list(node_key="a")[0]["quote"], "q")
            finally:
                st2.close()

    def test_cli_source_evidence_ingest(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            db = os.path.join(d, ".qmemory", "qMemory.db")
            def run(*args):
                out, err = io.StringIO(), io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    rc = cli.main(["--db", db, *args])
                self.assertEqual(rc, 0, err.getvalue())
                return out.getvalue()
            run("add", "A 判断", "--key", "a", "--as-of", "2026-12-20",
                "--falsified-by", "反例")
            out = run("source", "add", "--title", "公告", "--kind", "filing",
                      "--grade", "A", "--content", "正文", "--json")
            sid = json.loads(out)["data"]["id"]
            out = run("evidence", "add", "a", "--source", str(sid),
                      "--quote", "关键句", "--json")
            self.assertTrue(json.loads(out)["data"]["created"])
            out = run("source", "list", "--json")
            self.assertEqual(json.loads(out)["data"][0]["title"], "公告")
            out = run("get", "a", "--full", "--json")
            self.assertEqual(len(json.loads(out)["evidence"]), 1)
            p = os.path.join(d, "more.jsonl")
            Path(p).write_text(json.dumps({"type": "source", "title": "二报"}, ensure_ascii=False) + "\n",
                               encoding="utf-8")
            out = run("ingest", p, "--json")
            self.assertTrue(json.loads(out)["data"]["sources_created"])


if __name__ == "__main__":
    unittest.main()
