# -*- coding: utf-8 -*-
"""QM-01：install.py --uninstall 先读后写 —— 不能把 profile 里别的插件条目清空。"""
import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import ROOT  # noqa: E402


def _load_install():
    p = os.path.join(ROOT, "qmemory", "plugin", "install.py")
    spec = importlib.util.spec_from_file_location("qm_plugin_install", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestPluginInstall(unittest.TestCase):
    def test_uninstall_keeps_other_entries(self):
        inst = _load_install()
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            old = os.environ.get("DSH_HOME")
            os.environ["DSH_HOME"] = d
            try:
                base = Path(d) / "profiles" / "sdk"
                base.mkdir(parents=True)
                (base / "node_modules" / "dsh-plugin-qMemory").mkdir(parents=True)
                yml = base / "cordis.patch.yml"
                yml.write_text("- id: other\n  disabled: false\n\n- id: qmemory\n  disabled: true\n",
                               encoding="utf-8")
                rc = inst.uninstall("sdk")
                self.assertEqual(rc, 0)
                s = yml.read_text(encoding="utf-8")
                self.assertIn("- id: other", s)          # 别人的条目必须还在
                self.assertNotIn("id: qmemory", s)
            finally:
                if old is None:
                    os.environ.pop("DSH_HOME", None)
                else:
                    os.environ["DSH_HOME"] = old


if __name__ == "__main__":
    unittest.main()
