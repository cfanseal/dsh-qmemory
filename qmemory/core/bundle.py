# -*- coding: utf-8 -*-
"""可移植备份 bundle（0.8）：JSON + SHA-256 校验，不加密、不联网。

用于：
- 本地备份/还原；
- 换机迁移；
- 尚未有在线同步时的离线搬运（真多机同步仍属后续）。
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path

from . import __version__
from .store import SCHEMA_VERSION

FORMAT = "qmemory.bundle"
TABLES = ("meta", "nodes", "edges", "uses", "asserts", "candidates",
          "findings", "reviews", "impacts", "sources", "evidence", "outcomes")


def _canonical(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _checksum(payload: dict) -> str:
    p = {k: v for k, v in payload.items() if k not in ("sha256", "created_at")}
    return hashlib.sha256(_canonical(p).encode("utf-8")).hexdigest()


def make_bundle(store) -> dict:
    tables = {}
    counts = {}
    for name in TABLES:
        rows = [dict(r) for r in store.conn.execute("SELECT * FROM %s" % name).fetchall()]
        if name == "meta":
            # 同步游标是本地状态，不能进入 bundle；否则每次记录游标都会改变 bundle hash。
            rows = [r for r in rows if not str(r.get("key") or "").startswith("sync.")]
        tables[name] = rows
        counts[name] = len(rows)
    payload = {
        "format": FORMAT,
        "version": __version__,
        "schema_version": SCHEMA_VERSION,
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "tables": tables,
        "counts": counts,
    }
    payload["sha256"] = _checksum(payload)
    return payload


def verify_bundle(bundle: dict) -> None:
    if not isinstance(bundle, dict) or bundle.get("format") != FORMAT:
        raise ValueError("不是 qMemory bundle")
    got = str(bundle.get("sha256") or "")
    payload = {k: v for k, v in bundle.items() if k != "sha256"}
    if not got or got != _checksum(payload):
        raise ValueError("bundle 校验和不匹配（文件可能损坏或被篡改）")
    if int(bundle.get("schema_version") or 0) > int(SCHEMA_VERSION):
        raise ValueError("bundle schema v%s 高于当前 schema v%s" % (
            bundle.get("schema_version"), SCHEMA_VERSION))


def export_bundle(store, out_path) -> dict:
    bundle = make_bundle(store)
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(bundle, ensure_ascii=False, indent=2) + "\n",
                 encoding="utf-8", newline="\n")
    return {"path": str(p), "counts": bundle["counts"], "sha256": bundle["sha256"]}


def import_bundle(store, in_path, *, merge: bool = False) -> dict:
    p = Path(in_path)
    bundle = json.loads(p.read_text(encoding="utf-8"))
    verify_bundle(bundle)
    r = import_data(store, bundle, merge=merge)
    r["path"] = str(p)
    return r


def import_data(store, bundle: dict, *, merge: bool = False) -> dict:
    verify_bundle(bundle)
    tables = bundle.get("tables") or {}
    if not merge:
        nonempty = []
        for name in ("nodes", "edges", "uses", "asserts", "candidates",
                     "findings", "reviews", "impacts", "sources", "evidence", "outcomes"):
            n = store.conn.execute("SELECT COUNT(*) AS n FROM %s" % name).fetchone()["n"]
            if n:
                nonempty.append(name)
        if nonempty:
            raise ValueError("目标库非空（%s）；要覆盖合并请显式 --merge" % ",".join(nonempty))
    with store.transaction():
        for name in TABLES:
            rows = tables.get(name) or []
            for row in rows:
                if not isinstance(row, dict) or not row:
                    continue
                if name == "meta" and str(row.get("key") or "").startswith("sync."):
                    continue
                cols = list(row.keys())
                # 只接受当前表真实存在的列名，不把表/列名交给用户输入。
                known = {r[1] for r in store.conn.execute("PRAGMA table_info(%s)" % name)}
                cols = [c for c in cols if c in known]
                if not cols:
                    continue
                marks = ",".join("?" * len(cols))
                store.conn.execute(
                    "INSERT OR REPLACE INTO %s(%s) VALUES (%s)" % (name, ",".join(cols), marks),
                    [row[c] for c in cols])
    return {"counts": bundle.get("counts") or {},
            "sha256": bundle.get("sha256"), "merged": bool(merge)}
