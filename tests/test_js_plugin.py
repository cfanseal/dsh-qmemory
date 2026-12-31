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
    def test_node_plugin_cases(self):
        cmd = [shutil.which("node")] if shutil.which("node") else []
        env = None
        if not cmd:
            # DSH 桌面版自带 Electron/Node；没有独立 node 时用它跑同一套 JS 测试。
            exe = os.environ.get("DSH_NODE_EXECUTABLE")
            if exe and os.path.exists(exe):
                cmd = [exe]
                env = dict(os.environ)
                env["ELECTRON_RUN_AS_NODE"] = "1"
            else:
                self.skipTest("node 不在 PATH，也没有 DSH_NODE_EXECUTABLE")
        p = os.path.join(ROOT, "tests", "js", "plugin.test.mjs")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        r = subprocess.run(cmd + ["--test", p], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", env=env,
                           cwd=ROOT, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout[-2000:] + r.stderr[-2000:])


if __name__ == "__main__":
    unittest.main()
