# -*- coding: utf-8 -*-
"""MCP stdio 服务（0.8）：把 qMemory 判断台账暴露给任意 MCP 客户端。

协议：JSON-RPC 2.0，每行一条消息；stdout 只输出协议 JSON，日志/诊断走 stderr。
默认**只读**；写工具（add/review/revise/use）只有显式 `qmemory mcp --allow-write`
才进入 tools/list 并可执行。这个边界是 Host 侧强制，不依赖客户端提示。
"""
from __future__ import annotations

import json
import sys

from . import __version__, audit, embeddings, feedback, graph, impact, recall, report, review, revise

PROTOCOL_VERSIONS = ("2024-11-05", "2025-03-26", "2025-06-18")
WRITE_TOOLS = {"qmemory_add", "qmemory_review", "qmemory_revise", "qmemory_use"}


def _schema(properties, required=None):
    return {"type": "object", "properties": properties,
            "required": list(required or []), "additionalProperties": False}


def _tool_specs() -> list[dict]:
    return [
        {"name": "qmemory_search", "description": "Search project memory for judgments and related notes; read-only.",
         "inputSchema": _schema({
             "query": {"type": "string", "description": "Natural-language query."},
             "k": {"type": "integer", "minimum": 1, "maximum": 20},
         }, ["query"])},
        {"name": "qmemory_get", "description": "Get one judgment with edges, assertions, reviews and impacts.",
         "inputSchema": _schema({"key": {"type": "string"}}, ["key"])},
        {"name": "qmemory_review_queue", "description": "List open impacts, due assertions, stale nodes and orphaned assertions.",
         "inputSchema": _schema({"today": {"type": "string"}})},
        {"name": "qmemory_add", "description": "Add a judgment. as_of and falsified_by are required.",
         "inputSchema": _schema({
             "claim": {"type": "string"}, "kind": {"type": "string"},
             "as_of": {"type": "string"}, "falsified_by": {"type": "string"},
             "trigger": {"type": "string"}, "body": {"type": "string"},
             "confidence": {"type": "number", "minimum": 0, "maximum": 1},
         }, ["claim", "as_of", "falsified_by"])},
        {"name": "qmemory_review", "description": "Record a review. This is the only normal way to change a verdict.",
         "inputSchema": _schema({
             "key": {"type": "string"},
             "decision": {"type": "string", "enum": ["supported", "falsified", "inconclusive", "void", "deferred", "reopen"]},
             "evidence": {"type": "string"}, "assert_id": {"type": "integer"},
             "due_after": {"type": "string"}, "note": {"type": "string"},
             "confidence_after": {"type": "number", "minimum": 0, "maximum": 1},
             "request_id": {"type": "string"},
         }, ["key", "decision"])},
        {"name": "qmemory_revise", "description": "Revise a judgment into a new version. Pending assertions migrate unless new_proposition is true.",
         "inputSchema": _schema({
             "key": {"type": "string"}, "new_claim": {"type": "string"},
             "as_of": {"type": "string"}, "falsified_by": {"type": "string"},
             "note": {"type": "string"}, "new_proposition": {"type": "boolean"},
             "confidence": {"type": "number", "minimum": 0, "maximum": 1},
         }, ["key", "new_claim", "as_of", "falsified_by"])},
        {"name": "qmemory_use", "description": "Record use feedback; never changes a verdict.",
         "inputSchema": _schema({
             "key": {"type": "string"},
             "outcome": {"type": "string", "enum": ["accepted", "rejected"]},
             "right": {"type": "boolean"}, "purpose": {"type": "string"},
         }, ["key", "outcome"])},
        {"name": "qmemory_audit", "description": "Run audit rules and return findings plus open impact count.",
         "inputSchema": _schema({})},
        {"name": "qmemory_report", "description": "Produce a judgment-ledger report as Markdown or JSON.",
         "inputSchema": _schema({
             "key": {"type": "string"}, "since": {"type": "string"},
             "until": {"type": "string"}, "as_of": {"type": "string"},
             "format": {"type": "string", "enum": ["md", "json"]},
             "redact": {"type": "boolean"},
         })},
    ]


def _tools(allow_write: bool) -> list[dict]:
    return [t for t in _tool_specs() if allow_write or t["name"] not in WRITE_TOOLS]


def _full_get(store, key: str) -> dict:
    n = store.node_get(key)
    if n is None:
        raise KeyError("节点不存在：%s" % key)
    imps = {}
    for x in (impact.list_impacts(store, open_only=False, source=key) +
              impact.list_impacts(store, open_only=False, target=key)):
        imps[x["id"]] = x
    return {
        "node": n,
        "edges": store.edge_list(key=key),
        "asserts": store.assert_list(key=key),
        "reviews": review.review_list(store, key=key),
        "impacts": sorted(imps.values(), key=lambda x: x["id"], reverse=True),
        "evidence": store.evidence_list(node_key=key),
        "sources": _sources_for(store, key),
    }


def _sources_for(store, key: str) -> list[dict]:
    seen = {}
    for e in store.evidence_list(node_key=key):
        s = store.source_get(e["source_id"])
        if s is not None:
            seen[s["id"]] = s
    return list(seen.values())


def _dispatch(name: str, args: dict, store, allow_write: bool):
    a = args or {}
    if name in WRITE_TOOLS and not allow_write:
        raise PermissionError("MCP 服务当前只读；写工具需要 qmemory mcp --allow-write")
    if name == "qmemory_search":
        rows = recall.recall(store, str(a.get("query") or ""), k=int(a.get("k") or 6),
                             record_shown=False, embedder=embeddings.get_embedder())
        return rows
    if name == "qmemory_get":
        return _full_get(store, str(a.get("key") or ""))
    if name == "qmemory_review_queue":
        return review.review_queue(store, today=a.get("today"))
    if name == "qmemory_add":
        r = revise.remember(
            store, a.get("claim") or "", kind=a.get("kind") or "judgment",
            as_of=a.get("as_of"), falsified_by=a.get("falsified_by"),
            trigger=a.get("trigger"), body=a.get("body"),
            confidence=a.get("confidence"))
        graph.refresh(store)
        return r
    if name == "qmemory_review":
        return review.apply_review(
            store, a.get("key") or "", a.get("decision") or "",
            evidence=a.get("evidence") or "", assert_id=a.get("assert_id"),
            due_after=a.get("due_after"), note=a.get("note") or "",
            actor="user", requested_by="mcp", request_id=a.get("request_id"),
            confidence_after=a.get("confidence_after"))
    if name == "qmemory_revise":
        r = revise.revise(
            store, a.get("key") or "", note=a.get("note") or "",
            new_claim=a.get("new_claim"), as_of=a.get("as_of"),
            falsified_by=a.get("falsified_by"),
            new_proposition=bool(a.get("new_proposition")),
            confidence=a.get("confidence"))
        graph.refresh(store)
        return r
    if name == "qmemory_use":
        right = a.get("right")
        r = feedback.use(store, a.get("key") or "", a.get("outcome") or "accepted",
                         right=right if isinstance(right, bool) else None,
                         purpose=a.get("purpose") or "")
        graph.refresh(store)
        return r
    if name == "qmemory_audit":
        result = audit.run(store) if allow_write else audit.scan(store)
        result["open_impacts"] = impact.open_count(store)
        return result
    if name == "qmemory_report":
        rep = report.build_report(
            store, key=a.get("key"), since=a.get("since"), until=a.get("until"),
            as_of=a.get("as_of"), redact=bool(a.get("redact")))
        if (a.get("format") or "json") == "md":
            return {"format": "md", "markdown": report.render_markdown(rep)}
        return rep
    raise KeyError("unknown tool: %s" % name)


def _envelope(ok: bool, data=None, code: str = "", message: str = "") -> dict:
    return {"ok": bool(ok), "data": data if ok else None,
            "error": None if ok else {"code": code, "message": message}}


def _tool_result(env: dict) -> dict:
    return {
        "content": [{"type": "text", "text": json.dumps(env, ensure_ascii=False)}],
        "isError": not bool(env.get("ok")),
    }


def _rpc_error(req_id, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": int(code), "message": message}}


def handle_request(req, store, *, allow_write: bool = False):
    """处理一条 JSON-RPC 请求；通知返回 None。"""
    if not isinstance(req, dict):
        return _rpc_error(None, -32600, "invalid request")
    req_id = req.get("id")
    method = req.get("method")
    params = req.get("params") or {}
    if not isinstance(params, dict):
        params = {}
    is_notification = "id" not in req
    if not isinstance(method, str):
        return None if is_notification else _rpc_error(req_id, -32600, "invalid request")
    if method == "notifications/initialized" or method.startswith("notifications/"):
        return None
    if method == "initialize":
        requested = str(params.get("protocolVersion") or "")
        version = requested if requested in PROTOCOL_VERSIONS else "2024-11-05"
        return {"jsonrpc": "2.0", "id": req_id, "result": {
            "protocolVersion": version,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "dsh-qmemory", "version": __version__},
            "instructions": "qMemory judgment ledger. By default read-only; writes require --allow-write.",
        }}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": _tools(allow_write)}}
    if method == "tools/call":
        if not isinstance(params, dict) or not isinstance(params.get("name"), str):
            return _rpc_error(req_id, -32602, "tools/call requires name")
        name = params["name"]
        args = params.get("arguments") or {}
        try:
            data = _dispatch(name, args, store, allow_write)
            return {"jsonrpc": "2.0", "id": req_id,
                    "result": _tool_result(_envelope(True, data))}
        except PermissionError as e:
            return {"jsonrpc": "2.0", "id": req_id,
                    "result": _tool_result(_envelope(False, code="read_only", message=str(e)))}
        except review.ReviewError as e:
            return {"jsonrpc": "2.0", "id": req_id,
                    "result": _tool_result(_envelope(False, code=e.code, message=str(e)))}
        except (KeyError, ValueError, TypeError) as e:
            return {"jsonrpc": "2.0", "id": req_id,
                    "result": _tool_result(_envelope(False, code="invalid_argument",
                                                     message=str(e)))}
        except Exception as e:  # noqa: BLE001
            return {"jsonrpc": "2.0", "id": req_id,
                    "result": _tool_result(_envelope(False, code="internal_error",
                                                     message=str(e)[:500]))}
        return None
    if is_notification:
        return None
    return _rpc_error(req_id, -32601, "method not found: %s" % method)


def serve(store, *, allow_write: bool = False, instream=None, outstream=None,
          errstream=None) -> int:
    """阻塞式 stdio MCP 循环，直到输入 EOF。"""
    instream = instream or sys.stdin
    outstream = outstream or sys.stdout
    errstream = errstream or sys.stderr
    for line in instream:
        if not str(line).strip():
            continue
        try:
            req = json.loads(line)
        except ValueError as e:
            msg = _rpc_error(None, -32700, "parse error: %s" % e)
            outstream.write(json.dumps(msg, ensure_ascii=False) + "\n")
            outstream.flush()
            continue
        if isinstance(req, list):
            responses = [r for r in (handle_request(x, store, allow_write=allow_write)
                                     for x in req) if r is not None]
            if responses:
                outstream.write(json.dumps(responses, ensure_ascii=False) + "\n")
                outstream.flush()
            continue
        resp = handle_request(req, store, allow_write=allow_write)
        if resp is not None:
            outstream.write(json.dumps(resp, ensure_ascii=False) + "\n")
            outstream.flush()
    return 0
