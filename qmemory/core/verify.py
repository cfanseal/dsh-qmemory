# -*- coding: utf-8 -*-
"""验证闭环：falsified_by（证伪条件）· as_of（时效）· asserts（到期断言）。

- add_assertion / due_assertions / judge_assertion
- 断言判 false 且关联了 key → 节点 verdict='falsified'（亮度里的 confidence 掉到 0.1）
  判 true → verdict='supported'
- stale_nodes：active/settled 节点 as_of 早于 TTL 且 verdict='pending' → 过期未复员
"""
from __future__ import annotations

from datetime import date

from .util import to_date

DEFAULT_TTL_DAYS = 90


def add_assertion(store, text: str, due: str, *, key: str | None = None,
                  group: str = "default") -> int:
    return store.assert_add(text, due, key=key, group=group)


def due_assertions(store, today=None) -> list[dict]:
    """到期未判的断言（due <= today 且 status=pending）。"""
    t = to_date(today) or date.today()
    return [r for r in store.assert_list(status="pending") if (r.get("due") or "") <= t.isoformat()]


def judge_assertion(store, aid: int, status: str, note: str = "") -> dict:
    """判一条断言。status: true / false / void。false/true 会回写关联节点的 verdict。"""
    row = store.assert_judge(aid, status, note)
    k = row.get("key")
    if k:
        n = store.node_get(k)
        if n is not None:
            if status == "false":
                store.node_put(k, n["claim"], verdict="falsified")
            elif status == "true":
                store.node_put(k, n["claim"], verdict="supported")
    return row


def stale_nodes(store, today=None, ttl_days: int = DEFAULT_TTL_DAYS) -> list[dict]:
    """过期未复员：as_of 超过 TTL 且仍未判 supported/falsified 的活跃节点。"""
    t = to_date(today) or date.today()
    out = []
    for n in store.node_list(stage=("active", "settled")):
        d = to_date(n.get("as_of"))
        if d is None:
            continue
        if (t - d).days > int(ttl_days) and (n.get("verdict") or "pending") == "pending":
            out.append(n)
    out.sort(key=lambda x: (x.get("as_of") or "", x["key"]))
    return out


def report(store, today=None, ttl_days: int = DEFAULT_TTL_DAYS) -> dict:
    """一张验证体检表：到期断言 / 过期未复员 / 已证伪 / 已支撑。"""
    t = to_date(today) or date.today()
    due = due_assertions(store, t)
    stale = stale_nodes(store, t, ttl_days)
    all_asserts = store.assert_list()
    return {
        "today": t.isoformat(),
        "ttl_days": int(ttl_days),
        "due": due,
        "due_count": len(due),
        "stale": stale,
        "stale_count": len(stale),
        "asserts": {
            "pending": sum(1 for a in all_asserts if a["status"] == "pending"),
            "true": sum(1 for a in all_asserts if a["status"] == "true"),
            "false": sum(1 for a in all_asserts if a["status"] == "false"),
            "void": sum(1 for a in all_asserts if a["status"] == "void"),
        },
        "verdicts": {
            "pending": store.node_count() - sum(
                1 for n in store.node_list() if n["verdict"] in ("supported", "falsified")),
            "supported": sum(1 for n in store.node_list() if n["verdict"] == "supported"),
            "falsified": sum(1 for n in store.node_list() if n["verdict"] == "falsified"),
        },
    }
