# -*- coding: utf-8 -*-
"""复核（review）：verdict 的唯一写入口（0.6 判断台账）。

状态机（设计 §6.1/§6.2）：
    pending ──supported──> supported
    pending/supported ──falsified──> falsified
    falsified ──reopen──> pending          （必须 evidence + note）
    supported ──falsified──> falsified
    inconclusive/deferred：不改 verdict，只写 reviews.due_after
    void：不改 verdict，只作废断言（assert_id 必填）
    superseded/retired：普通 review 拒绝

关键纪律：
- 永不改写 asserts.due；原始 due 用于 review_on_time_rate。
- 排期两层：assert_id 级 + key 节点级，各自取最新一行 due_after，再取二者 max。
- 一次 review + assert + node + impacts 在同一事务里（BEGIN IMMEDIATE）。
- request_id 非空时幂等；空串归一化为 NULL。
"""
from __future__ import annotations

from datetime import date
from typing import Any

from . import impact
from .util import now_iso, to_date

DECISIONS = ("supported", "falsified", "inconclusive", "void", "deferred", "reopen")
SCHEDULING_DECISIONS = ("inconclusive", "deferred", "reopen")
ACTIVE_STAGES = ("active", "settled")
_REASONS_FOR_REOPEN = ("falsified", "contradicted")


class ReviewError(ValueError):
    """带稳定 code 的业务错误，供 CLI JSON / DSH 工具返回。"""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = str(code)


def _clean(v) -> str:
    return str(v or "").strip()


def _normalize_request_id(v) -> str | None:
    s = _clean(v)
    return s or None


def _latest_due_after(conn, *, key: str, assert_id: int | None) -> str | None:
    if assert_id is not None:
        row = conn.execute(
            "SELECT due_after FROM reviews WHERE assert_id=?"
            " AND decision IN ('inconclusive','deferred','reopen')"
            " AND due_after IS NOT NULL ORDER BY id DESC LIMIT 1",
            (int(assert_id),),
        ).fetchone()
    else:
        row = conn.execute(
            "SELECT due_after FROM reviews WHERE assert_id IS NULL AND key=?"
            " AND decision IN ('inconclusive','deferred','reopen')"
            " AND due_after IS NOT NULL ORDER BY id DESC LIMIT 1",
            (key,),
        ).fetchone()
    return str(row["due_after"]) if row is not None and row["due_after"] else None


def latest_assert_due_after(store, aid: int) -> str | None:
    return _latest_due_after(store.conn, key="", assert_id=int(aid))


def latest_key_due_after(store, key: str) -> str | None:
    return _latest_due_after(store.conn, key=key, assert_id=None)


def effective_due(store, assertion: dict) -> str:
    """生效到期日：两层最新 due_after 的 max；都没有才回退原始 due。"""
    values = []
    aid = assertion.get("id")
    if aid is not None:
        v = latest_assert_due_after(store, int(aid))
        if v:
            values.append(v)
    if assertion.get("key"):
        v = latest_key_due_after(store, assertion["key"])
        if v:
            values.append(v)
    if values:
        return max(values)
    return str(assertion.get("due") or "")


def _node_level_hides(store, key: str, today: str) -> bool:
    v = latest_key_due_after(store, key)
    return bool(v and v > today)


def _any_pending_assert_hides(store, key: str, today: str) -> bool:
    for a in store.assert_list(status="pending", key=key):
        v = latest_assert_due_after(store, int(a["id"]))
        if v and v > today:
            return True
    return False


def stale_visible(store, node: dict, today: str) -> bool:
    key = node["key"]
    if _node_level_hides(store, key, today):
        return False
    if _any_pending_assert_hides(store, key, today):
        return False
    return True


def _row(store, rid: int) -> dict | None:
    r = store.conn.execute("SELECT * FROM reviews WHERE id=?", (int(rid),)).fetchone()
    return dict(r) if r is not None else None


def review_list(store, *, key: str | None = None, limit: int = 500) -> list[dict]:
    sql = "SELECT * FROM reviews WHERE 1=1"
    args: list = []
    if key:
        sql += " AND key=?"
        args.append(key)
    sql += " ORDER BY id DESC LIMIT ?"
    args.append(int(limit))
    return [dict(r) for r in store.conn.execute(sql, args).fetchall()]


def reviews_for_key(store, key: str, limit: int = 500) -> list[dict]:
    return review_list(store, key=key, limit=limit)


def review_get(store, rid: int) -> dict | None:
    return _row(store, rid)


def _add_impact_summary(impacts: list[dict]) -> list[dict]:
    out = []
    for x in impacts:
        out.append({
            "id": x.get("id"), "source_key": x.get("source_key"),
            "target_key": x.get("target_key"), "reason": x.get("reason"),
            "depth": x.get("depth"), "created": bool(x.get("created")),
            "path": x.get("path") or [],
        })
    return out


def apply_review(store, key: str, decision: str, *, evidence: str = "",
                 assert_id: int | None = None, due_after: str | None = None,
                 note: str = "", actor: str = "user", requested_by: str = "user",
                 request_id: str | None = None, confidence_after: float | None = None,
                 today: str | None = None, max_impact_depth: int | None = None,
                 refresh_graph: bool = True) -> dict:
    key = _clean(key)
    decision = _clean(decision)
    if not key:
        raise ReviewError("unknown_key", "key 不能为空")
    if decision not in DECISIONS:
        raise ReviewError("invalid_decision", "decision 必须是 %s，收到 %r" % (DECISIONS, decision))
    rid_key = _normalize_request_id(request_id)
    evidence = _clean(evidence)
    note = _clean(note)
    actor = _clean(actor) or "user"
    requested_by = _clean(requested_by) or "user"
    if confidence_after is not None:
        try:
            confidence_after = float(confidence_after)
        except (TypeError, ValueError):
            raise ReviewError("invalid_confidence", "confidence_after 必须是 0..1 的数字")
        if not (0.0 <= confidence_after <= 1.0):
            raise ReviewError("invalid_confidence", "confidence_after 必须在 0..1")
    if due_after is not None:
        d = to_date(due_after)
        if d is None:
            raise ReviewError("invalid_due", "due_after 必须是 YYYY-MM-DD，收到 %r" % (due_after,))
        due_after = d.isoformat()
    try:
        aid = int(assert_id) if assert_id is not None and str(assert_id) != "" else None
    except (TypeError, ValueError):
        raise ReviewError("assert_not_found", "assert_id 必须是整数")
    # 幂等检查放在最前：同 request_id 重试不再校验/写入。
    if rid_key is not None:
        existing = store.conn.execute(
            "SELECT * FROM reviews WHERE request_id=?", (rid_key,)).fetchone()
        if existing is not None:
            er = dict(existing)
            return {
                "review": er, "key": er["key"], "verdict": (store.node_get(er["key"]) or {}).get("verdict"),
                "impacts": [], "impacts_closed": [], "duplicate": True,
            }

    if decision in ("supported", "falsified") and not evidence:
        raise ReviewError("evidence_required", "%s 需要非空 evidence" % decision)
    if decision == "reopen":
        if not evidence:
            raise ReviewError("evidence_required", "reopen 需要非空 evidence")
        if not note:
            raise ReviewError("note_required", "reopen 需要非空 note")
    if decision in ("inconclusive", "deferred"):
        if not due_after:
            raise ReviewError("due_required", "%s 需要 due_after" % decision)
        if decision == "inconclusive" and not (evidence or note):
            raise ReviewError("evidence_required", "inconclusive 需要 evidence 或具体 note")
    if decision == "void" and aid is None:
        raise ReviewError("assert_not_found", "void 必须指定 assert_id")

    created_impacts: list[dict] = []
    closed_impacts = 0
    reopened_asserts = 0
    # 事务内：任何校验失败都完整回滚。
    with store.transaction():
        node = store.node_get(key)
        if node is None:
            raise ReviewError("unknown_key", "没有这个 key：%s" % key)
        prev = node.get("verdict") or "pending"
        if node.get("stage") not in ACTIVE_STAGES:
            raise ReviewError(
                "invalid_stage", "节点 stage=%s，只允许 active/settled 节点普通 review" % node.get("stage"))

        assertion = None
        if aid is not None:
            assertion = store.assert_get(aid)
            if assertion is None:
                raise ReviewError("assert_not_found", "断言不存在：%s" % aid)
            akey = _clean(assertion.get("key"))
            if akey and akey != key:
                raise ReviewError(
                    "assert_key_mismatch", "断言 #%s 属于 %s，不属于 %s" % (aid, akey, key))
            if not akey:
                # 空 key 绑定到本次 review 的 key（同事务，失败会回滚）。
                store.conn.execute("UPDATE asserts SET key=? WHERE id=?", (key, aid))
                assertion["key"] = key
            if decision in ("supported", "falsified"):
                pass
            elif decision in ("inconclusive", "deferred"):
                if assertion.get("status") != "pending":
                    raise ReviewError(
                        "invalid_assert_state",
                        "%s 只能续期 pending 断言，断言 #%s 当前=%s" % (
                            decision, aid, assertion.get("status")))
            elif decision == "reopen":
                if assertion.get("status") not in ("false", "pending"):
                    raise ReviewError(
                        "invalid_assert_state",
                        "reopen 只能重开 false/pending 断言，断言 #%s 当前=%s" % (
                            aid, assertion.get("status")))
            # void 允许对任何状态的断言做“此断言不再适用”。
        elif decision == "void":
            raise ReviewError("assert_not_found", "void 必须指定 assert_id")

        # verdict 状态机
        if prev == "falsified":
            if decision not in ("reopen", "void"):
                raise ReviewError(
                    "invalid_transition",
                    "节点当前 verdict=falsified；要重新相信请先 reopen 或 revise，不能直接 %s" % decision)
        elif decision == "reopen":
            raise ReviewError("invalid_transition", "只有 falsified 节点可以 reopen，当前=%s" % prev)

        if decision == "supported":
            next_verdict = "supported"
        elif decision == "falsified":
            next_verdict = "falsified"
        elif decision == "reopen":
            next_verdict = "pending"
        else:
            next_verdict = prev

        now = now_iso()
        cur = store.conn.execute(
            "INSERT INTO reviews(key, assert_id, decision, evidence, note, actor, requested_by,"
            " previous_verdict, next_verdict, due_after, confidence_after, request_id, created_at)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (key, aid, decision, evidence, note, actor, requested_by,
             prev, next_verdict, due_after, confidence_after, rid_key, now),
        )
        rid = int(cur.lastrowid)

        # 节点 verdict / confidence（不触碰 brightness；由 graph.refresh 重算）
        if next_verdict != prev or confidence_after is not None:
            sets: list[str] = ["updated_at=?"]
            args: list[Any] = [now]
            if next_verdict != prev:
                sets.append("verdict=?")
                args.append(next_verdict)
            if confidence_after is not None:
                sets.append("confidence=?")
                args.append(confidence_after)
            args.append(key)
            store.conn.execute("UPDATE nodes SET %s WHERE key=?" % ", ".join(sets), args)

        # 断言状态（排期 due 一律不改；只在 review 行里写 due_after）
        if assertion is not None:
            if decision == "supported":
                store.conn.execute(
                    "UPDATE asserts SET status='true', note=?, judged_at=? WHERE id=?",
                    (note, now, aid))
            elif decision == "falsified":
                store.conn.execute(
                    "UPDATE asserts SET status='false', note=?, judged_at=? WHERE id=?",
                    (note, now, aid))
            elif decision == "void":
                store.conn.execute(
                    "UPDATE asserts SET status='void', note=?, judged_at=? WHERE id=?",
                    (note, now, aid))
            elif decision == "reopen":
                store.conn.execute(
                    "UPDATE asserts SET status='pending', note=?, judged_at=NULL WHERE id=?",
                    (note, aid))
                reopened_asserts = 1
            # inconclusive / deferred 保持 pending，不动断言与原始 due
        elif decision == "reopen":
            # QM-76：不带 assert_id 的 reopen 也要把该节点已判 false 的断言拉回
            # pending；否则节点回到 pending，但这些断言永远不会再进到期队列。
            cur = store.conn.execute(
                "UPDATE asserts SET status='pending', note=?, judged_at=NULL"
                " WHERE key=? AND status='false'", (note, key))
            reopened_asserts = int(cur.rowcount or 0)

        if decision == "falsified":
            created_impacts = impact.propagate(
                store, key, "falsified", "review:%d" % rid,
                max_depth=max_impact_depth)
        if decision in ("supported", "falsified", "void"):
            closed_impacts += impact.close_for_target(
                store, key, status="reviewed", resolved_by="review:%d" % rid)
        if decision == "reopen":
            closed_impacts += impact.close_for_source(
                store, key, status="ignored", resolved_by="reopen:%d" % rid,
                reasons=_REASONS_FOR_REOPEN)
            if closed_impacts:
                store.conn.execute(
                    "UPDATE reviews SET note=? WHERE id=?",
                    ((note + " [reopen closed impacts: %d]" % closed_impacts).strip(), rid))

        review_row = _row(store, rid)

    # 事务提交后再刷新星图（失败不应回滚已经成立的 review）。
    if refresh_graph:
        try:
            from . import graph
            graph.refresh(store)
        except Exception:  # noqa: BLE001
            pass
    return {
        "review": review_row,
        "key": key,
        "verdict": next_verdict,
        "impacts": _add_impact_summary(created_impacts),
        "impacts_closed": closed_impacts,
        "asserts_reopened": reopened_asserts,
        "duplicate": False,
        "due_for_queue": effective_due(store, assertion) if assertion is not None else due_after,
    }


def review_queue(store, today=None, ttl_days: int = 90) -> dict:
    """统一复核队列：open_impacts > due_asserts > stale_nodes > orphaned_asserts。"""
    from . import verify
    t = to_date(today) or date.today()
    today_s = t.isoformat()
    # 这里用 verify 的窗口，确保 verify / review-queue / 工具同一口径。
    due = verify.due_assertions(store, t)
    stale = [n for n in verify.stale_nodes(store, t, ttl_days)
             if stale_visible(store, n, today_s)]
    open_impacts = impact.list_impacts(store, open_only=True)
    nodes = {n["key"]: n for n in store.node_list()}
    orphaned = []
    for a in store.assert_list(status="pending"):
        k = a.get("key")
        if k and k in nodes and nodes[k].get("stage") in ("superseded", "retired"):
            orphaned.append(a)
    # 组内稳定排序
    stale.sort(key=lambda x: (x.get("as_of") or "", x["key"]))
    orphaned.sort(key=lambda x: (x.get("due") or "", int(x["id"])))
    return {
        "today": today_s,
        "priority": ["open_impacts", "due_asserts", "stale_nodes", "orphaned_asserts"],
        "open_impacts": open_impacts,
        "due_asserts": due,
        "stale_nodes": stale,
        "orphaned_asserts": orphaned,
        "counts": {
            "open_impacts": len(open_impacts),
            "due_asserts": len(due),
            "stale_nodes": len(stale),
            "orphaned_asserts": len(orphaned),
            "total": len(open_impacts) + len(due) + len(stale) + len(orphaned),
        },
        "priority_order": ["open_impacts", "due_asserts", "stale_nodes", "orphaned_asserts"],
    }
