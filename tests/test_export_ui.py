# -*- coding: utf-8 -*-
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import TODAY, StoreCase  # noqa: E402

from qmemory.core import export, graph, ui  # noqa: E402
from qmemory.core.store import Store  # noqa: E402


class TestExport(StoreCase):
    def setUp(self):
        super().setUp()
        self.add("inv.pb", "PB 分位刻画估值位置", title="PB 分位", trigger="PB分位",
                 tags="投研,估值", body="正文第一行\n正文第二行", confidence=0.83)
        self.add("learn.ar", "主动回忆比重读更有效", title="主动回忆", trigger="主动回忆",
                 kind="judgment")
        graph.refresh(self.store, today=TODAY)
        self.store.edge_add("inv.pb", "learn.ar", "relates", strength=3.0)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_export_files(self):
        out = Path(self.tmp.name) / "memory"
        r = export.export_markdown(self.store, out, today=TODAY)
        self.assertEqual(r["nodes"], 2)
        self.assertTrue((out / "INDEX.md").exists())
        self.assertTrue((out / "_star_map.json").exists())
        md = next(out.glob("inv.pb-*.md")).read_text(encoding="utf-8")
        self.assertIn("key: inv.pb", md)
        self.assertIn("# PB 分位", md)
        self.assertIn("PB 分位刻画估值位置", md)
        self.assertIn("## Body", md)
        self.assertIn("## 边", md)
        self.assertIn("learn.ar", md)
        self.assertIn("confidence: 0.83", md)
        idx = (out / "INDEX.md").read_text(encoding="utf-8")
        self.assertIn("inv.pb", idx)

    def test_parse_roundtrip_fields(self):
        out = Path(self.tmp.name) / "memory"
        export.export_markdown(self.store, out, today=TODAY)
        d = export.parse_markdown(next(out.glob("inv.pb-*.md")).read_text(encoding="utf-8"))
        self.assertEqual(d["front"]["key"], "inv.pb")
        self.assertEqual(d["title"], "PB 分位")
        self.assertEqual(d["claim"], "PB 分位刻画估值位置")
        self.assertEqual(d["body"], "正文第一行\n正文第二行")
        self.assertEqual(d["front"]["tags"], "投研,估值")
        self.assertEqual(d["front"]["confidence"], "0.83")

    def test_import_into_new_store(self):
        out = Path(self.tmp.name) / "memory"
        export.export_markdown(self.store, out, today=TODAY)
        st2 = Store(":memory:")
        self.addCleanup(st2.close)
        r = export.import_markdown(st2, out)
        self.assertEqual(r["added"], 2)
        self.assertEqual(r["updated"], 0)
        n = st2.node_get("inv.pb")
        self.assertEqual(n["claim"], "PB 分位刻画估值位置")
        self.assertEqual(n["title"], "PB 分位")
        self.assertEqual(n["trigger"], "PB分位")
        self.assertEqual(n["tags"], "投研,估值")
        self.assertEqual(n["body"], "正文第一行\n正文第二行")
        self.assertEqual(n["as_of"], "2026-12-20")
        self.assertEqual(n["falsified_by"], "若出现反例则证伪")
        self.assertAlmostEqual(n["confidence"], 0.83)
        self.assertEqual(n["hits"], 0)          # 运行账不回灌
        # 再导一次 → updated
        r2 = export.import_markdown(st2, out)
        self.assertEqual(r2["updated"], 2)
        self.assertEqual(r2["added"], 0)

    def test_import_missing_dir(self):
        with self.assertRaises(FileNotFoundError):
            export.import_markdown(self.store, Path(self.tmp.name) / "nope")

    def test_export_import_sources_evidence_roundtrip(self):
        sid, _ = self.store.source_add(
            title="2025 年报", kind="filing", publisher="公司公告", grade="A",
            url="https://example.com/2025.pdf", published_at="2025-03-31",
            content="年报正文")
        self.store.evidence_add(
            "inv.pb", sid, stance="supports", quote="PB 分位处于历史低位",
            locator="p.12", weight=0.8, note="估值章节")
        out = Path(self.tmp.name) / "memory"
        r = export.export_markdown(self.store, out, today=TODAY)
        self.assertEqual(r["sources"], 1)
        self.assertEqual(r["evidence"], 1)
        self.assertTrue((out / "sources.jsonl").exists())
        self.assertTrue((out / "evidence.jsonl").exists())
        md = next(out.glob("inv.pb-*.md")).read_text(encoding="utf-8")
        self.assertIn("## 证据", md)
        self.assertIn("2025 年报", md)
        self.assertIn("PB 分位处于历史低位", md)
        parsed = export.parse_markdown(md)
        self.assertEqual(parsed["claim"], "PB 分位刻画估值位置")
        self.assertEqual(parsed["body"], "正文第一行\n正文第二行")
        self.assertNotIn("PB 分位处于历史低位", next(out.glob("learn.ar-*.md")).read_text(
            encoding="utf-8"))

        st2 = Store(":memory:")
        self.addCleanup(st2.close)
        r2 = export.import_markdown(st2, out)
        self.assertEqual(r2["sources_created"], 1)
        self.assertEqual(r2["evidence_created"], 1)
        rows = st2.evidence_list(node_key="inv.pb")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["source_title"], "2025 年报")
        self.assertEqual(rows[0]["quote"], "PB 分位处于历史低位")
        self.assertEqual(rows[0]["locator"], "p.12")
        self.assertAlmostEqual(rows[0]["weight"], 0.8)
        self.assertEqual(rows[0]["source_grade"], "A")
        self.assertEqual(rows[0]["source_url"], "https://example.com/2025.pdf")
        self.assertEqual(st2.source_list()[0]["content"], "年报正文")
        # 再导一次：节点与证据层都保持幂等。
        r3 = export.import_markdown(st2, out)
        self.assertEqual(r3["sources_created"], 0)
        self.assertEqual(r3["sources_existing"], 1)
        self.assertEqual(r3["evidence_created"], 0)
        self.assertEqual(r3["evidence_existing"], 1)

    def test_import_old_export_without_sidecars(self):
        out = Path(self.tmp.name) / "memory"
        export.export_markdown(self.store, out, today=TODAY)
        (out / "sources.jsonl").unlink()
        (out / "evidence.jsonl").unlink()
        st2 = Store(":memory:")
        self.addCleanup(st2.close)
        r = export.import_markdown(st2, out)
        self.assertEqual(r["added"], 2)
        self.assertEqual(r["sources_created"], 0)
        self.assertEqual(r["evidence_created"], 0)


class TestUi(StoreCase):
    def test_render_html_embeds_data(self):
        self.add("a", "节点 A", title="A")
        graph.refresh(self.store, today=TODAY)
        html = ui.render_html(self.store, today=TODAY)
        self.assertIn("<!DOCTYPE html>", html)
        self.assertIn('id="data"', html)
        self.assertIn('"key": "a"', html)
        self.assertIn("dsh-qMemory", html)
        with tempfile.TemporaryDirectory() as d:
            p = ui.write(self.store, Path(d) / "index.html", today=TODAY)
            self.assertTrue(p.exists())
            self.assertGreater(p.stat().st_size, 2000)


if __name__ == "__main__":
    unittest.main()
