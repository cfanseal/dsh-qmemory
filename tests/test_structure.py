# -*- coding: utf-8 -*-
"""目录规划自检：顶层布局、源码模块、文档、运行期目录约定。

守的是 docs/STRUCTURE.md 里的约定 —— 改了目录结构，这里必须跟着改。
"""
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import ROOT  # noqa: E402

PACKAGE_MODULES = {
    "__init__.py", "__main__.py", "store.py", "util.py", "config.py", "graph.py",
    "recall.py", "feedback.py", "revise.py", "verify.py", "emerge.py", "score.py",
    "audit.py", "export.py", "ui.py", "gate.py", "bench.py", "cli.py",
}


class TestRepoLayout(unittest.TestCase):
    def test_top_level_dirs(self):
        for d in ("qmemory", "tests", "docs", "bench", "plugin", "examples", "templates"):
            self.assertTrue(Path(ROOT, d).is_dir(), "缺少目录：%s" % d)

    def test_top_level_files(self):
        for f in ("README.md", "AGENTS.md", "LICENSE", "pyproject.toml",
                  ".gitignore", ".gitattributes"):
            self.assertTrue(Path(ROOT, f).is_file(), "缺少文件：%s" % f)

    def test_package_modules_complete(self):
        got = {p.name for p in Path(ROOT, "qmemory").glob("*.py") if p.is_file()}
        self.assertEqual(got, PACKAGE_MODULES)

    def test_tests_dir_has_cases(self):
        files = sorted(Path(ROOT, "tests").glob("test_*.py"))
        self.assertGreaterEqual(len(files), 14)
        self.assertTrue(Path(ROOT, "tests", "_base.py").is_file())
        self.assertTrue(Path(ROOT, "tests", "README.md").is_file())

    def test_docs_present(self):
        for f in ("DESIGN.md", "METRICS.md", "COMPARISON.md", "STRUCTURE.md",
                  "BENCHMARK.md", "BENCHMARK_hard.md"):
            self.assertTrue(Path(ROOT, "docs", f).is_file(), "缺少文档：%s" % f)

    def test_runtime_dirs_gitignored(self):
        gi = Path(ROOT, ".gitignore").read_text(encoding="utf-8")
        for token in (".qmemory/", "memory/", "*.db"):
            self.assertIn(token, gi)

    def test_plugin_layout(self):
        for f in ("cordis.patch.yml", "package.json", "lib/index.js", "install.py"):
            self.assertTrue(Path(ROOT, "plugin", f).is_file(), "缺少插件文件：%s" % f)
        yml = Path(ROOT, "plugin", "cordis.patch.yml").read_text(encoding="utf-8")
        self.assertIn("- id: qmemory", yml)

    def test_bench_and_template_data(self):
        for f in ("corpus.jsonl", "golden.jsonl", "golden_hard.jsonl", "README.md"):
            self.assertTrue(Path(ROOT, "bench", f).is_file(), "缺少 bench 文件：%s" % f)
        for f in ("seed.jsonl", "README.md"):
            self.assertTrue(Path(ROOT, "templates", "investing", f).is_file())
        self.assertTrue(Path(ROOT, "examples", "quickstart.py").is_file())


if __name__ == "__main__":
    unittest.main()
