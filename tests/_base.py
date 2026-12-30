# -*- coding: utf-8 -*-
"""测试基类：把项目根加入 sys.path，提供一个内存库的 StoreCase。"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (HERE, ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from qmemory.core.store import Store  # noqa: E402

TODAY = "2026-12-30"


class StoreCase(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.addCleanup(self.store.close)

    def add(self, key, claim, **kw):
        kw.setdefault("as_of", "2026-12-20")
        kw.setdefault("falsified_by", "若出现反例则证伪")
        return self.store.node_put(key, claim, **kw)
