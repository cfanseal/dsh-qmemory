# -*- coding: utf-8 -*-
"""0.9 最小在线同步：HTTP + token + bundle + 显式 merge。"""
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import StoreCase  # noqa: E402

from qmemory.core import sync  # noqa: E402
from qmemory.core.store import Store  # noqa: E402


class TestSync(StoreCase):
    def setUp(self):
        super().setUp()
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tmp.cleanup)
        self.srv = sync.make_server(self.tmp.name, host="127.0.0.1", port=0, token="t-secret")
        self.base = "http://127.0.0.1:%d" % self.srv.server_address[1]
        self.th = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self.th.start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def test_push_pull_status_and_auth(self):
        self.add("a", "A 同步判断")
        r = sync.push(self.store, self.base, "t-secret", "proj")
        self.assertTrue(r["sha256"])
        # 已同步游标存在时，重复 push 同内容可以走 If-Match 正常通过。
        r2 = sync.push(self.store, self.base, "t-secret", "proj")
        self.assertEqual(r2["sha256"], r["sha256"])
        st = sync.status(self.store, self.base, "t-secret", "proj")
        self.assertTrue(st["in_sync"])
        st2 = Store(":memory:")
        try:
            pr = sync.pull(st2, self.base, "t-secret", "proj")
            self.assertEqual(pr["name"], "proj")
            self.assertEqual(st2.node_get("a")["claim"], "A 同步判断")
        finally:
            st2.close()
        with self.assertRaises(RuntimeError):
            sync.status(self.store, self.base, "wrong", "proj")

    def test_pull_nonempty_requires_merge(self):
        self.add("a", "A")
        sync.push(self.store, self.base, "t-secret", "proj")
        st2 = Store(":memory:")
        try:
            st2.node_put("x", "本地已有", as_of="2026-12-20", falsified_by="反例")
            with self.assertRaises(ValueError):
                sync.pull(st2, self.base, "t-secret", "proj")
            sync.pull(st2, self.base, "t-secret", "proj", merge=True)
            self.assertEqual(st2.node_get("a")["claim"], "A")
        finally:
            st2.close()

    def test_bad_name_and_token_required(self):
        self.add("a", "A")
        with self.assertRaises(ValueError):
            sync.push(self.store, self.base, "t-secret", "../evil")
        old = os.environ.pop("QMEMORY_SYNC_TOKEN", None)
        try:
            with self.assertRaises(ValueError):
                sync.push(self.store, self.base, "", "proj")
        finally:
            if old is not None:
                os.environ["QMEMORY_SYNC_TOKEN"] = old

    def test_tls_cert_and_ca(self):
        cert = str(Path(__file__).parent / "fixtures" / "tls_cert.pem")
        key = str(Path(__file__).parent / "fixtures" / "tls_key.pem")
        data_dir = os.path.join(self.tmp.name, "tls")
        srv = sync.make_server(data_dir, host="127.0.0.1", port=0, token="t-secret",
                               tls_cert=cert, tls_key=key)
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        base = "https://127.0.0.1:%d" % srv.server_address[1]
        self.add("tls.a", "TLS 判断")
        try:
            r = sync.push(self.store, base, "t-secret", "tlsproj", cafile=cert)
            self.assertTrue(r["sha256"])
            st = sync.status(self.store, base, "t-secret", "tlsproj", cafile=cert)
            self.assertTrue(st["in_sync"])
            with self.assertRaises(RuntimeError):
                sync.status(self.store, base, "t-secret", "tlsproj")
        finally:
            srv.shutdown()
            srv.server_close()

    def test_push_conflict_requires_force(self):
        self.add("a", "A")
        sync.push(self.store, self.base, "t-secret", "proj")
        st2 = Store(":memory:")
        try:
            st2.node_put("b", "B 另一台设备", as_of="2026-12-20", falsified_by="反例")
            with self.assertRaises(RuntimeError):
                sync.push(st2, self.base, "t-secret", "proj")
            sync.push(st2, self.base, "t-secret", "proj", force=True)
            st3 = Store(":memory:")
            try:
                sync.pull(st3, self.base, "t-secret", "proj")
                self.assertEqual(st3.node_get("b")["claim"], "B 另一台设备")
            finally:
                st3.close()
        finally:
            st2.close()


if __name__ == "__main__":
    unittest.main()
