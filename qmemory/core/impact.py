# -*- coding: utf-8 -*-
"""判断的影响传播（0.6 判断台账）。

本模块只负责“哪些下游会受影响”这笔账，**不修改下游 verdict**：
- 只有 direction='forward' 的边参与传播；存量边迁移为 legacy，不自动猜测。
- 支持/适用/迁移 三类语义边向下游传播，默认深度 2。
- contradicts 只在 1 跳内生成 contradicted 影响。
- fp = sha1(source_key|target_key|reason)，source_ref 变化不产生重复 open 行；
  关闭后的历史行保留，允许未来再生成新的 open 行。
"""
from __future__ import annotations

import hashlib
import json
from collections import deque

from .util import now_iso

IMPACT_RELS = ("supports", "applies", "migrates")
TENSION_RELS = ("contradicts",)
ACTIVE_STAGES = ("active", "settled")
IMPACT_STATUSES = ("open", "reviewed", "ignored")
DEFAULT_DEPTH = 2


def fingerprint(source_key: str, target_key: str, reason: str) -> str:
    raw = "%s|%s|%s" % (source_key, target_key, reason)
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()


def _json_path(path: list[dict]) -> str:
    return json.dumps(path, ensure_ascii=False, sort_keys=True)


def _decode(row: dict) -> dict:
    try:
        row["path"] = json.loads(row.get("path") or "[]")
    except (TypeError, ValueError):
        row["path"] = []
    return row


def _upsert_open(conn, source_key: str, target_key: str, reason: str,
                 source_ref: str, depth: int, path: list[dict]) -> tuple[int, bool]:
    fp = fingerprint(source_key, target_key, reason)
    now = now_iso()
    row = conn.execute(
        "SELECT id FROM impacts WHERE fp=? AND status='open'", (fp,)).fetchone()
    if row is not None:
        # R08 QM-67：同一 open 影响只更新证据指针/路径，不再堆行。
        conn.execute(
            "UPDATE impacts SET source_ref=?, depth=?, path=? WHERE id=?",
            (source_ref, int(depth), _json_path(path), int(row["id"])),
        )
        return int(row["id"]), False
    cur = conn.execute(
        "INSERT INTO impacts(source_key, target_key, reason, source_ref, depth, path,"
        " status, created_at, fp) VALUES (?,?,?,?,?,?, 'open', ?, ?)",
        (source_key, target_key, reason, source_ref or "", int(depth),
         _json_path(path), now, fp),
    )
    return int(cur.lastrowid), True


def propagate(store, source_key: str, reason: str, source_ref: str,
              max_depth: int | None = None) -> list[dict]:
    """从 source_key 沿 forward 语义边 BFS，生成 open impacts。

    reason: falsified | revised。调用方必须已开启事务（或接受逐条自动提交前的原子
    由 SQLite 单条语句保证；review/revise 会在 store.transaction() 内调用）。
    """
    if getattr(store, "_tx_depth", 0) > 0:
        return _propagate_locked(store, source_key, reason, source_ref, max_depth)
    with store.transaction():
        return _propagate_locked(store, source_key, reason, source_ref, max_depth)


def _propagate_locked(store, source_key: str, reason: str, source_ref: str,
                      max_depth: int | None) -> list[dict]:
    if reason not in ("falsified", "revised"):
        raise ValueError("impact reason 只能是 falsified / revised，收到 %r" % reason)
    depth_limit = DEFAULT_DEPTH if max_depth is None else max(1, int(max_depth))
    conn = store.conn
    created: list[dict] = []
    # (source_key, path_here)
    queue: deque[tuple[str, str, list[dict]]] = deque()
    queue.append((source_key, "", []))
    visited = {source_key}
    while queue:
        current, _rel, path = queue.popleft()
        if len(path) >= depth_limit:
            continue
        edges = conn.execute(
            "SELECT a, b, rel FROM edges WHERE a=? AND direction='forward'"
            " AND rel IN (%s) ORDER BY id" % ",".join("?" * len(IMPACT_RELS)),
            (current, *IMPACT_RELS),
        ).fetchall()
        for e in edges:
            target = str(e["b"])
            target_node = store.node_get(target)
            if target_node is None or target_node.get("stage") not in ACTIVE_STAGES:
                continue
            if target in visited:
                # fp 固定为 (source,target,reason)：只保留第一次/最短路径，不再更新。
                continue
            new_path = path + [{"from": current, "rel": e["rel"], "to": target}]
            impact_id, is_new = _upsert_open(
                conn, source_key, target, reason, source_ref, len(new_path), new_path)
            created.append({
                "id": impact_id, "source_key": source_key, "target_key": target,
                "reason": reason, "depth": len(new_path), "path": new_path,
                "created": is_new,
            })
            visited.add(target)
            if len(new_path) < depth_limit:
                queue.append((target, e["rel"], new_path))
        # contradicts 只从源节点走 1 跳；不作为后续语义传播的中间边。
        if current == source_key:
            contra = conn.execute(
                "SELECT a, b, rel FROM edges WHERE a=? AND direction='forward'"
                " AND rel IN (%s) ORDER BY id" % ",".join("?" * len(TENSION_RELS)),
                (current, *TENSION_RELS),
            ).fetchall()
            for e in contra:
                target = str(e["b"])
                target_node = store.node_get(target)
                if target_node is None or target_node.get("stage") not in ACTIVE_STAGES:
                    continue
                cpath = [{"from": current, "rel": e["rel"], "to": target}]
                impact_id, is_new = _upsert_open(
                    conn, source_key, target, "contradicted", source_ref, 1, cpath)
                created.append({
                    "id": impact_id, "source_key": source_key, "target_key": target,
                    "reason": "contradicted", "depth": 1, "path": cpath,
                    "created": is_new,
                })
    return created


def close_for_source(store, source_key: str, *, status: str = "ignored",
                     reasons: tuple[str, ...] = ("falsified", "contradicted"),
                     resolved_by: str = "") -> int:
    if getattr(store, "_tx_depth", 0) > 0:
        return _close_for_source_locked(store, source_key, status, reasons, resolved_by)
    with store.transaction():
        return _close_for_source_locked(store, source_key, status, reasons, resolved_by)


def _close_for_source_locked(store, source_key: str, status: str,
                             reasons: tuple[str, ...], resolved_by: str) -> int:
    conn = store.conn
    if status not in IMPACT_STATUSES:
        raise ValueError("impact status 非法：%r" % status)
    now = now_iso()
    marks = ",".join("?" * len(reasons))
    cur = conn.execute(
        "UPDATE impacts SET status=?, resolved_at=?, resolved_by=?"
        " WHERE source_key=? AND status='open' AND reason IN (%s)" % marks,
        (status, now, resolved_by or "", source_key, *reasons),
    )
    return int(cur.rowcount)


def close_for_target(store, target_key: str, *, status: str = "reviewed",
                     resolved_by: str = "") -> int:
    if getattr(store, "_tx_depth", 0) > 0:
        return _close_for_target_locked(store, target_key, status, resolved_by)
    with store.transaction():
        return _close_for_target_locked(store, target_key, status, resolved_by)


def _close_for_target_locked(store, target_key: str, status: str,
                             resolved_by: str) -> int:
    if status not in IMPACT_STATUSES:
        raise ValueError("impact status 非法：%r" % status)
    now = now_iso()
    cur = store.conn.execute(
        "UPDATE impacts SET status=?, resolved_at=?, resolved_by=?"
        " WHERE target_key=? AND status='open'",
        (status, now, resolved_by or "", target_key),
    )
    return int(cur.rowcount)


def resolve(store, impact_id: int, status: str, *, note: str = "",
            by: str = "user") -> dict:
    """人工收口一条 open impact（reviewed / ignored）。"""
    if status not in ("reviewed", "ignored"):
        raise ValueError("impact 收口 status 只能是 reviewed / ignored，收到 %r" % status)
    row = store.conn.execute("SELECT * FROM impacts WHERE id=?", (int(impact_id),)).fetchone()
    if row is None:
        raise KeyError("impact 不存在：%s" % impact_id)
    resolved_by = "%s:%s" % (by, note) if note else by
    with store.transaction():
        store.conn.execute(
            "UPDATE impacts SET status=?, resolved_at=?, resolved_by=? WHERE id=?",
            (status, now_iso(), resolved_by, int(impact_id)),
        )
    out = store.conn.execute("SELECT * FROM impacts WHERE id=?", (int(impact_id),)).fetchone()
    return _decode(dict(out))


def list_impacts(store, *, open_only: bool = True, target: str | None = None,
                 source: str | None = None, limit: int = 500) -> list[dict]:
    sql = "SELECT * FROM impacts WHERE 1=1"
    args: list = []
    if open_only:
        sql += " AND status='open'"
    if target:
        sql += " AND target_key=?"
        args.append(target)
    if source:
        sql += " AND source_key=?"
        args.append(source)
    sql += " ORDER BY id DESC LIMIT ?"
    args.append(int(limit))
    rows = [dict(r) for r in store.conn.execute(sql, args).fetchall()]
    return [_decode(r) for r in rows]


def open_count(store) -> int:
    row = store.conn.execute("SELECT COUNT(*) AS n FROM impacts WHERE status='open'").fetchone()
    return int(row["n"] if row is not None else 0)


def legacy_edges(store) -> list[dict]:
    """存量未确认方向的语义/张力边；audit 用。"""
    rels = IMPACT_RELS + TENSION_RELS
    rows = store.conn.execute(
        "SELECT * FROM edges WHERE direction='legacy' AND rel IN (%s)"
        " ORDER BY id" % ",".join("?" * len(rels)), rels,
    ).fetchall()
    return [dict(r) for r in rows]
