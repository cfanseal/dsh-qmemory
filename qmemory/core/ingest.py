# -*- coding: utf-8 -*-
"""批量摄取（0.10）：JSONL → sources / evidence。

每行一个 JSON：
  {"type":"source", "title":"...", "kind":"filing", "publisher":"...", "url":"...",
   "published_at":"2026-12-20", "grade":"A", "content":"...", "tags":"..."}
  {"type":"evidence", "node":"thesis.key", "source_id":12, "stance":"supports",
   "quote":"...", "locator":"p.12", "weight":0.8}
也可以用 source_url / source_title 代替 source_id；重复 source/evidence 幂等。
这是“批量落证据”入口，不自动生成判断、不改 verdict。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

def import_jsonl(store, path, *, max_errors: int = 50) -> dict:
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError("JSONL 文件不存在：%s" % p)
    stats: dict[str, Any] = {
        "lines": 0, "sources_created": 0, "sources_existing": 0,
        "evidence_created": 0, "evidence_existing": 0, "errors": 0,
        "path": str(p),
    }
    errors: list[dict] = []
    for lineno, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        stats["lines"] += 1
        try:
            rec = json.loads(line)
        except ValueError as e:
            stats["errors"] += 1
            if len(errors) < max_errors:
                errors.append({"line": lineno, "error": "invalid json: %s" % e})
            continue
        if not isinstance(rec, dict):
            stats["errors"] += 1
            if len(errors) < max_errors:
                errors.append({"line": lineno, "error": "record must be an object"})
            continue
        typ = str(rec.get("type") or ("source" if rec.get("title") else "evidence"))
        try:
            if typ == "source":
                sid, created = store.source_add(
                    title=rec.get("title") or "", kind=rec.get("kind") or "note",
                    publisher=rec.get("publisher") or "", url=rec.get("url") or "",
                    published_at=rec.get("published_at"), grade=rec.get("grade") or "C",
                    tags=rec.get("tags") or "", content=rec.get("content") or "")
                stats["sources_created" if created else "sources_existing"] += 1
            elif typ == "evidence":
                node = rec.get("node") or rec.get("node_key") or ""
                sid = rec.get("source_id")
                if sid is None:
                    src = store.source_find(url=rec.get("source_url"),
                                            title=rec.get("source_title"))
                    if src is None:
                        raise KeyError("evidence 找不到 source（source_id/source_url/source_title）")
                    sid = src["id"]
                eid, created = store.evidence_add(
                    node, int(sid), stance=rec.get("stance") or "supports",
                    quote=rec.get("quote") or "", locator=rec.get("locator") or "",
                    weight=rec.get("weight", 1.0), note=rec.get("note") or "")
                stats["evidence_created" if created else "evidence_existing"] += 1
            else:
                raise ValueError("unknown record type: %r" % typ)
        except (KeyError, ValueError, TypeError) as e:
            stats["errors"] += 1
            if len(errors) < max_errors:
                errors.append({"line": lineno, "error": str(e)})
    stats["error_detail"] = errors
    return stats
