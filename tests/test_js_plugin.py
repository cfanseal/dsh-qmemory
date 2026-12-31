# -*- coding: utf-8 -*-
"""QM-28：JS 侧路由的最小测试（node --test；没装 node 就 skip）。"""
import os
import shutil
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import ROOT  # noqa: E402


class TestJsPlugin(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "node 不在 PATH")
    def test_node_plugin_cases(self):
        p = os.path.join(ROOT, "tests", "js", "plugin.test.mjs")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        r = subprocess.run(["node", "--test", p], capture_output=True, text=True,
                           encoding="utf-8", errors="replace",
                           cwd=ROOT, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout[-2000:] + r.stderr[-2000:])


if __name__ == "__main__":
    unittest.main()
