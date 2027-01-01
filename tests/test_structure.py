# -*- coding: utf-8 -*-
"""目录规划自检：包布局（qmemory/core + qmemory/plugin）、文档、运行期目录约定。

守的是 docs/STRUCTURE.md 里的约定 —— 改了目录结构，这里必须跟着改。
"""
import os
import sys
import unittest
import json
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import ROOT  # noqa: E402

PACKAGE_TOP = {"__init__.py", "__main__.py"}
CORE_MODULES = {
    "__init__.py", "store.py", "util.py", "config.py", "graph.py", "recall.py",
    "feedback.py", "revise.py", "verify.py", "emerge.py", "score.py", "audit.py",
    "export.py", "ui.py", "gate.py", "bench.py", "cli.py",
    "scopes.py", "jobs.py", "admin.py", "trail.py", "review.py", "impact.py",
    "report.py", "calibration.py", "archive.py", "ledger_ui.py", "mcp.py", "bundle.py",
    "sync.py", "embeddings.py", "views.py", "ingest.py", "sdk.py", "console_ui.py",
}
PLUGIN_FILES = {"cordis.patch.yml", "package.json", "install.py", "lib/index.js"}


class TestRepoLayout(unittest.TestCase):
    def test_top_level_dirs(self):
        for d in ("qmemory", "tests", "docs", "bench", "examples", "templates", "rust"):
            self.assertTrue(Path(ROOT, d).is_dir(), "缺少目录：%s" % d)
        # 插件已收进包内 → 顶层不应再出现 plugin/
        self.assertFalse(Path(ROOT, "plugin").exists(), "顶层不应再有 plugin/（应在 qmemory/plugin/）")

    def test_top_level_files(self):
        for f in ("README.md", "AGENTS.md", "LICENSE", "pyproject.toml",
                  ".gitignore", ".gitattributes"):
            self.assertTrue(Path(ROOT, f).is_file(), "缺少文件：%s" % f)

    def test_package_top_is_thin(self):
        """包顶层只放入口：__init__.py / __main__.py；代码在 core/，插件在 plugin/。"""
        got = {p.name for p in Path(ROOT, "qmemory").iterdir() if p.is_file() and p.suffix == ".py"}
        self.assertEqual(got, PACKAGE_TOP)
        self.assertTrue(Path(ROOT, "qmemory", "core").is_dir())
        self.assertTrue(Path(ROOT, "qmemory", "plugin").is_dir())

    def test_core_modules_complete(self):
        got = {p.name for p in Path(ROOT, "qmemory", "core").glob("*.py") if p.is_file()}
        self.assertEqual(got, CORE_MODULES)

    def test_plugin_lives_inside_package(self):
        base = Path(ROOT, "qmemory", "plugin")
        for f in ("cordis.patch.yml", "package.json", "install.py", "lib/index.js"):
            self.assertTrue((base / f).is_file(), "缺少插件文件：qmemory/plugin/%s" % f)
        yml = (base / "cordis.patch.yml").read_text(encoding="utf-8")
        self.assertIn("- id: qmemory", yml)

    def test_plugin_display_metadata(self):
        """DSH 插件展示三件套：engines/导出、双语 locale + 详情、图标/预览资源。"""
        base = Path(ROOT, "qmemory", "plugin")
        pkg = json.loads((base / "package.json").read_text(encoding="utf-8"))
        self.assertEqual(pkg.get("engines", {}).get("dsh"), "^0.4.0-rc.2")
        for exp in ("./locale/*.json", "./icon", "./package.json"):
            self.assertIn(exp, pkg.get("exports", {}))
        for f in ("lib", "client.js", "locale", "docs", "cordis.patch.yml", "icon.svg", "install.py", "README.md"):
            self.assertIn(f, pkg.get("files", []))
        self.assertEqual(pkg.get("exports", {}).get("./client"), "./client.js")
        client = pkg.get("dsh", {}).get("client", {})
        self.assertEqual(client.get("platform"), "web")
        self.assertIn("@deepseek-ai/dsh-client-ui-conversation", client.get("inject", []))
        self.assertTrue((base / "client.js").is_file(), "缺少插件客户端半壳：client.js")
        for loc, detail in (("en", "docs/DETAIL.md"), ("zh", "docs/DETAIL.zh.md")):
            data = json.loads((base / "locale" / (loc + ".json")).read_text(encoding="utf-8"))
            meta = data["meta"]
            self.assertTrue(meta.get("title"))
            self.assertTrue(meta.get("description"))
            self.assertEqual(meta.get("detail"), detail)
            doc = base / detail
            self.assertTrue(doc.is_file(), "缺少详情文档：%s" % detail)
            txt = doc.read_text(encoding="utf-8").strip()
            self.assertEqual(len(txt.splitlines()), 1, "详情文档只应有一行特性图")
            self.assertIn("preview.svg", txt)
        for svg, cap in (("icon.svg", 256 * 1024), ("docs/preview.svg", 1024 * 1024)):
            raw = (base / svg).read_bytes()
            txt = raw.decode("utf-8")
            self.assertLess(len(raw), cap)
            for bad in ("<script", "<style", "<text", "foreignObject", "onload=", "onclick="):
                self.assertNotIn(bad, txt)
        preview = (base / "docs" / "preview.svg").read_text(encoding="utf-8")
        self.assertIn('width="640" height="360" viewBox="0 0 640 360"', preview)

    def test_pyproject_entry_point(self):
        txt = Path(ROOT, "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn("qmemory.core.cli:main", txt)
        self.assertIn('"qmemory.core"', txt)
        self.assertIn('"qmemory.demo"', txt)
        self.assertIn('"*.sql"', txt)

    def test_tests_dir_has_cases(self):
        files = sorted(Path(ROOT, "tests").glob("test_*.py"))
        self.assertGreaterEqual(len(files), 14)
        self.assertTrue(Path(ROOT, "tests", "_base.py").is_file())
        self.assertTrue(Path(ROOT, "tests", "README.md").is_file())

    def test_docs_present(self):
        for f in ("DESIGN.md", "METRICS.md", "COMPARISON.md", "STRUCTURE.md",
                  "BENCHMARK.md", "BENCHMARK_hard.md",
                  "DESIGN_SCOPES.md", "DESIGN_SCOPES_PLUS.md", "DESIGN_ADMIN_UI.md",
                  "API.md", "DESIGN_0.12.md", "DEMO.md"):
            self.assertTrue(Path(ROOT, "docs", f).is_file(), "缺少文档：%s" % f)
        static_demo = Path(ROOT, "docs", "demo", "index.html")
        self.assertTrue(static_demo.is_file(), "缺少静态 Demo：docs/demo/index.html")
        html = static_demo.read_text(encoding="utf-8")
        for marker in ("qm-static-data", "STATIC DEMO", "qMemory 静态 Demo"):
            self.assertIn(marker, html)
        for leaked in ("Thomas", "C:\\Users", "C:/Users"):
            self.assertNotIn(leaked, html)

    def test_runtime_dirs_gitignored(self):
        gi = Path(ROOT, ".gitignore").read_text(encoding="utf-8")
        for token in (".qmemory/", "memory/", "*.db"):
            self.assertIn(token, gi)

    def test_bench_and_template_data(self):
        for f in ("corpus.jsonl", "golden.jsonl", "golden_hard.jsonl", "README.md"):
            self.assertTrue(Path(ROOT, "bench", f).is_file(), "缺少 bench 文件：%s" % f)
        for f in ("seed.jsonl", "README.md"):
            self.assertTrue(Path(ROOT, "templates", "investing", f).is_file())
        self.assertTrue(Path(ROOT, "examples", "quickstart.py").is_file())


if __name__ == "__main__":
    unittest.main()
