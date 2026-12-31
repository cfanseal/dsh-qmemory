# -*- coding: utf-8 -*-
"""归档 / 恢复 / 软删除（0.7）。

- archive：节点 stage=retired，写 archived_at/archive_reason；挂在该 key 的 pending 断言
  一并置 void（保留历史），台账/报告仍可检索。
- restore：只恢复 retired 节点到 active；已作废的断言不复活。
- delete：带留痕的软删除；archive_reason 固定为 'deleted' 或 'deleted: <reason>'，
  与普通归档可区分（QM-77）；不物理删除 reviews/impacts/asserts。
"""
from __future__ import annotations

from .util import now_iso


def _node(store, key: str) -> dict:
    n = store.node_get(key)
    if n is None:
        raise KeyError("节点不存在：%s" % key)
    return n


def archive(store, key: str, reason: str = "", *, as_delete: bool = False) -> dict:
    key = str(key).strip()
    if not key:
        raise ValueError("key 不能为空")
    reason = (reason or "").strip()
    if as_delete:
        # QM-77：只改默认值不够；用户自定义 reason 时也要在落库值上保留 delete 标记。
        reason = "deleted" if not reason else (
            reason if reason.startswith("deleted:") else "deleted: " + reason)
    else:
        reason = reason or "archived"
    now = now_iso()
    with store.transaction():
        _node(store, key)
        store.conn.execute(
            "UPDATE nodes SET stage='retired', archived_at=?, archive_reason=?, updated_at=?"
            " WHERE key=?", (now, reason, now, key))
        note = "[%s] %s" % ("deleted" if as_delete else "archived", reason)
        store.conn.execute(
            "UPDATE asserts SET status='void', note=?, judged_at=?"
            " WHERE key=? AND status='pending'",
            (note, now, key))
    try:
        from . import graph
        graph.refresh(store)
    except Exception:  # noqa: BLE001
        pass
    return store.node_get(key)


def restore(store, key: str) -> dict:
    key = str(key).strip()
    if not key:
        raise ValueError("key 不能为空")
    with store.transaction():
        n = _node(store, key)
        if (n.get("stage") or "active") != "retired":
            raise ValueError("节点 %s 不是 retired 状态，不能 restore" % key)
        now = now_iso()
        store.conn.execute(
            "UPDATE nodes SET stage='active', archived_at=NULL, archive_reason=NULL,"
            " updated_at=? WHERE key=?", (now, key))
    try:
        from . import graph
        graph.refresh(store)
    except Exception:  # noqa: BLE001
        pass
    return store.node_get(key)


def soft_delete(store, key: str, reason: str = "") -> dict:
    return archive(store, key, reason=reason, as_delete=True)
