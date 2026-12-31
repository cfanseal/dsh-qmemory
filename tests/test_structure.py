# -*- coding: utf-8 -*-
"""目录规划自检：包布局（qmemory/core + qmemory/plugin）、文档、运行期目录约定。

守的是 docs/STRUCTURE.md 里的约定 —— 改了目录结构，这里必须跟着改。
"""
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import ROOT  # noqa: E402

PACKAGE_TOP = {"__init__.py", "__main__.py"}
CORE_MODULES = {
    "__init__.py", "store.py", "util.py", "config.py", "graph.py", "recall.py",
    "feedback.py", "revise.py", "verify.py", "emerge.py", "score.py", "audit.py",
    "export.py", "ui.py", "gate.py", "bench.py", "cli.py",
    "scopes.py", "jobs.py", "admin.py", "trail.py",
}
PLUGIN_FILES = {"cordis.patch.yml", "package.json", "install.py", "lib/index.js"}


class TestRepoLayout(unittest.TestCase):
    def test_top_level_dirs(self):
        for d in ("qmemory", "tests", "docs", "bench", "examples", "templates"):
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

    def test_pyproject_entry_point(self):
        txt = Path(ROOT, "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn("qmemory.core.cli:main", txt)
        self.assertIn('"qmemory.core"', txt)

    def test_tests_dir_has_cases(self):
        files = sorted(Path(ROOT, "tests").glob("test_*.py"))
        self.assertGreaterEqual(len(files), 14)
        self.assertTrue(Path(ROOT, "tests", "_base.py").is_file())
        self.assertTrue(Path(ROOT, "tests", "README.md").is_file())

    def test_docs_present(self):
        for f in ("DESIGN.md", "METRICS.md", "COMPARISON.md", "STRUCTURE.md",
                  "BENCHMARK.md", "BENCHMARK_hard.md",
                  "DESIGN_SCOPES.md", "DESIGN_SCOPES_PLUS.md", "DESIGN_ADMIN_UI.md"):
            self.assertTrue(Path(ROOT, "docs", f).is_file(), "缺少文档：%s" % f)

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
