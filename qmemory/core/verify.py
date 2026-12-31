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
    """到期未判的断言：status=pending 且 effective_due <= today。

    0.6：inconclusive/deferred/reopen 的排期写在 reviews.due_after，
    不改 asserts.due；这里统一用 effective_due（assert 级 + 节点级取 max）。
    """
    from . import review

    t = to_date(today) or date.today()
    out = []
    for r in store.assert_list(status="pending"):
        if (review.effective_due(store, r) or "") <= t.isoformat():
            out.append(r)
    return out


def judge_assertion(store, aid: int, status: str, note: str = "") -> dict:
    """判一条断言。status: true / false / void。

    - 有 key：转调 review.apply_review，review 成为 verdict 唯一入口；
      false/true 必须带 evidence（旧接口的 note 充当证据）。
    - 无 key：保留旧行为，直接写 asserts。
    """
    if status not in ("true", "false", "void"):
        raise ValueError("status 只能是 true / false / void，收到 %r" % (status,))
    row = store.assert_get(aid)
    if row is None:
        raise KeyError("断言不存在：%s" % aid)
    k = row.get("key")
    if k:
        from . import review
        decision = {"true": "supported", "false": "falsified", "void": "void"}[status]
        review.apply_review(
            store, k, decision, evidence=note, assert_id=aid, note=note,
            actor="cli", requested_by="user", refresh_graph=False)
    else:
        store.assert_judge(aid, status, note)
    return store.assert_get(aid)  # type: ignore[return-value]


def stale_nodes(store, today=None, ttl_days: int = DEFAULT_TTL_DAYS) -> list[dict]:
    """过期未复员：as_of 超过 TTL 且仍未判 supported/falsified 的活跃节点。"""
    from . import review

    t = to_date(today) or date.today()
    out = []
    for n in store.node_list(stage=("active", "settled")):
        d = to_date(n.get("as_of"))
        if d is None:
            continue
        if (t - d).days > int(ttl_days) and (n.get("verdict") or "pending") == "pending":
            # QM-R08-69 / R09-73：有未来节点级或断言级排期的 stale 节点，到期前隐藏。
            if not review.stale_visible(store, n, t.isoformat()):
                continue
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
