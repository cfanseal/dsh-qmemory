# -*- coding: utf-8 -*-
"""0.8 MCP stdio 服务：只读边界、工具调用、JSON-RPC 形态。"""
import io
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import StoreCase  # noqa: E402

from qmemory.core import mcp  # noqa: E402
from qmemory.core.store import Store  # noqa: E402


class TestMcp(StoreCase):
    def call(self, method, params=None, allow_write=False, rid=1):
        req = {"jsonrpc": "2.0", "id": rid, "method": method}
        if params is not None:
            req["params"] = params
        return mcp.handle_request(req, self.store, allow_write=allow_write)

    def tool(self, name, args=None, allow_write=False):
        return self.call("tools/call", {"name": name, "arguments": args or {}},
                         allow_write=allow_write)

    def tool_env(self, resp):
        return json.loads(resp["result"]["content"][0]["text"])

    def test_initialize_and_protocol(self):
        r = self.call("initialize", {"protocolVersion": "2025-06-18"})
        self.assertEqual(r["result"]["protocolVersion"], "2025-06-18")
        self.assertEqual(r["result"]["serverInfo"]["name"], "dsh-qmemory")
        self.assertIn("tools", r["result"]["capabilities"])
        self.assertEqual(self.call("ping")["result"], {})
        self.assertIsNone(mcp.handle_request(
            {"jsonrpc": "2.0", "method": "notifications/initialized"}, self.store))
        self.assertEqual(self.call("nope")["error"]["code"], -32601)

    def test_readonly_tool_list_and_write_denied(self):
        names = {t["name"] for t in self.call("tools/list")["result"]["tools"]}
        self.assertIn("qmemory_search", names)
        self.assertIn("qmemory_report", names)
        self.assertFalse(names & mcp.WRITE_TOOLS)
        env = self.tool_env(self.tool("qmemory_add", {
            "claim": "x", "as_of": "2026-12-20", "falsified_by": "反例",
        }))
        self.assertFalse(env["ok"])
        self.assertEqual(env["error"]["code"], "read_only")
        names2 = {t["name"] for t in self.call("tools/list", allow_write=True)["result"]["tools"]}
        self.assertTrue(mcp.WRITE_TOOLS <= names2)

    def test_read_tools_and_audit_scan(self):
        self.add("a", "PB 分位判断", trigger="PB分位")
        self.add("b", "下游判断")
        self.store.edge_add("a", "b", "supports")
        self.store.assert_add("到期", "2026-12-01", key="a")
        got = self.tool_env(self.tool("qmemory_get", {"key": "a"}))
        self.assertTrue(got["ok"])
        self.assertEqual(got["data"]["node"]["key"], "a")
        search = self.tool_env(self.tool("qmemory_search", {"query": "PB 分位", "k": 3}))
        self.assertTrue(search["ok"])
        self.assertTrue(search["data"])
        q = self.tool_env(self.tool("qmemory_review_queue", {"today": "2026-12-30"}))
        self.assertTrue(q["ok"])
        self.assertGreaterEqual(q["data"]["counts"]["due_asserts"], 1)
        before = len(self.store.finding_list(status=None))
        aud = self.tool_env(self.tool("qmemory_audit"))
        self.assertTrue(aud["ok"])
        self.assertEqual(len(self.store.finding_list(status=None)), before,
                         "只读 MCP audit 不应写 findings")
        rep = self.tool_env(self.tool("qmemory_report", {"key": "a", "format": "md"}))
        self.assertTrue(rep["ok"])
        self.assertIn("审计报告", rep["data"]["markdown"])

    def test_write_tools_with_allow_write(self):
        r = self.tool_env(self.tool("qmemory_add", {
            "claim": "MCP 写入", "as_of": "2026-12-20", "falsified_by": "反例",
        }, allow_write=True))
        self.assertTrue(r["ok"])
        key = r["data"]["node"]["key"]
        rv = self.tool_env(self.tool("qmemory_review", {
            "key": key, "decision": "supported", "evidence": "证据",
        }, allow_write=True))
        self.assertTrue(rv["ok"])
        self.assertEqual(self.store.node_get(key)["verdict"], "supported")
        rv2 = self.tool_env(self.tool("qmemory_revise", {
            "key": key, "new_claim": "MCP 修订", "as_of": "2026-12-20",
            "falsified_by": "反例2",
        }, allow_write=True))
        self.assertTrue(rv2["ok"])
        self.assertTrue(rv2["data"]["new_key"])
        use = self.tool_env(self.tool("qmemory_use", {
            "key": key, "outcome": "accepted",
        }, allow_write=True))
        self.assertTrue(use["ok"])

    def test_serve_lines(self):
        inp = io.StringIO("\n".join([
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                        "params": {"protocolVersion": "2024-11-05"}}),
            json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
            json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}),
            "not json",
        ]) + "\n")
        out = io.StringIO()
        self.assertEqual(mcp.serve(self.store, instream=inp, outstream=out), 0)
        lines = [json.loads(x) for x in out.getvalue().splitlines() if x.strip()]
        self.assertEqual(len(lines), 3)
        self.assertEqual(lines[0]["id"], 1)
        self.assertEqual(lines[1]["id"], 2)
        self.assertEqual(lines[2]["error"]["code"], -32700)


if __name__ == "__main__":
    unittest.main()
