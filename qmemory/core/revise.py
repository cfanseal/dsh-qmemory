# -*- coding: utf-8 -*-
"""写入与修订：remember（必填 as_of + falsified_by）· revise（旧版降权不删）· 冲突提醒。

纪律（继承 Brain3.8X）：
- 写一条知识**必填** falsified_by（什么证据会证伪它）+ as_of（时效）
  → 逃生阀 allow_missing=True（CLI `--no-falsified`）会把 escape=1 写进库、留痕
- 修订不删旧版：旧节点 stage=superseded（亮度 ×0.3），新节点 supersedes=旧 key
- 冲突只提醒不自动改：写入前 find_conflicts 给出相似节点，由人判断
"""
from __future__ import annotations

from . import impact
from .util import now_iso, sha1_short, tokenize

CONFLICT_THRESHOLD = 0.55


def _jaccard(a: set, b: set) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def auto_key(claim: str) -> str:
    return "k." + sha1_short(claim.strip(), 10)


def find_conflicts(store, claim: str, *, exclude: str | None = None,
                   threshold: float = CONFLICT_THRESHOLD, limit: int = 5) -> list[dict]:
    """找与 claim 词面相似的活跃节点（只提醒，不自动改）。"""
    toks = set(tokenize(claim))
    out = []
    for n in store.node_list(stage=("active", "settled")):
        if n["key"] == exclude:
            continue
        nt = set(tokenize("%s %s" % (n.get("title") or "", n.get("claim") or "")))
        j = _jaccard(toks, nt)
        if j >= threshold:
            out.append({"key": n["key"], "title": n.get("title"),
                        "claim": n.get("claim"), "similarity": round(j, 3)})
    out.sort(key=lambda x: (-x["similarity"], x["key"]))
    return out[:limit]


def remember(store, claim: str, *, key: str | None = None, kind: str = "judgment",
             title: str | None = None, body: str | None = None, trigger: str | None = None,
             tags=(), entities=(), as_of: str | None = None, falsified_by: str | None = None,
             verdict: str | None = None, scope: str = "default",
             allow_missing: bool = False, confidence: float | None = None) -> dict:
    """写一条知识。必填 as_of + falsified_by；返回 {node, conflicts, escape}。"""
    claim = (claim or "").strip()
    if not claim:
        raise ValueError("claim 不能为空")
    missing = [name for name, v in (("as_of", as_of), ("falsified_by", falsified_by)) if not v]
    if missing and not allow_missing:
        raise ValueError(
            "写知识必填 %s（falsified_by=什么证据会证伪它，as_of=知识时效）；"
            "确要跳过请传 allow_missing=True（会记 escape=1 留痕）" % "、".join(missing)
        )
    k = (key or "").strip() or auto_key(claim)
    old = store.node_get(k)
    if old is not None and old.get("stage") == "superseded":
        # QM-07：不能把 superseded 复活成 active（superseded_by 还留着会自相矛盾）
        raise ValueError(
            "节点 %s 已 superseded（被 %s 取代）：请用 qmemory revise，或换一个 key"
            % (k, old.get("superseded_by") or "?"))
    node = store.node_put(
        k, claim, kind=kind, title=title or claim[:60], body=body, trigger=trigger,
        tags=list(tags) if not isinstance(tags, str) else tags,
        entities=list(entities) if not isinstance(entities, str) else entities,
        stage="active", as_of=as_of, falsified_by=falsified_by,
        verdict=verdict or "pending", scope=scope, escape=bool(missing),
        confidence=confidence,
    )
    conflicts = find_conflicts(store, claim, exclude=k)
    return {"node": node, "conflicts": conflicts, "escape": bool(missing)}


def revise(store, key: str, note: str = "", new_claim: str | None = None, *,
           new_key: str | None = None, new_title: str | None = None,
           as_of: str | None = None, falsified_by: str | None = None,
           new_proposition: bool = False, confidence: float | None = None) -> dict:
    """修订一条知识。

    - 只给 note：正文追加 `[revise] note`，revise_count+1（不改 claim）
    - 给 new_claim：新节点继承旧节点的 kind/tags/trigger/scope/falsified_by，
      supersedes=旧 key；旧节点 stage=superseded、superseded_by=新 key（降权不删）
    - 默认把旧版本的 pending asserts 迁到新版本（保留 due，写 migrated_from）；
      只有 new_proposition=True 才把 pending asserts 置 void（旧 true/false 保留）。
    """
    old = store.node_get(key)
    if old is None:
        raise KeyError("节点不存在：%s" % key)
    note = (note or "").strip()
    if not new_claim and not note:
        raise ValueError("revise 至少要给 note 或 new_claim")
    if new_proposition and not new_claim:
        raise ValueError("new_proposition 需要同时给 new_claim")
    n_old = int(old.get("revise_count") or 0)

    if not new_claim:
        body = (old.get("body") or "").rstrip()
        body = (body + ("\n" if body else "") + "[revise] " + note).strip()
        node = store.node_update(key, body=body, revise_count=n_old + 1)
        return {"key": key, "new_key": None, "node": node}

    new_claim = new_claim.strip()
    n = n_old + 1
    nk = (new_key or "").strip() or "%s.v%d" % (key, n)
    if store.node_get(nk) is not None:
        nk = "%s.v%d.%s" % (key, n, sha1_short(new_claim, 4))
    body = ("修订自 %s：%s" % (key, note)).strip() if note else "修订自 %s" % key
    node = store.node_put(
        nk, new_claim, kind=old.get("kind"), title=new_title or new_claim[:60],
        body=body, trigger=old.get("trigger"), tags=old.get("tags"),
        entities=old.get("entities"), stage="active",
        as_of=as_of or old.get("as_of"),
        falsified_by=falsified_by if falsified_by is not None else old.get("falsified_by"),
        verdict="pending", scope=old.get("scope"), supersedes=key,
        confidence=confidence,
    )
    store.node_update(key, stage="superseded", superseded_by=nk, revise_count=n)
    migrated = 0
    voided = 0
    created_impacts: list[dict] = []
    with store.transaction():
        pending = store.assert_list(status="pending", key=key)
        if new_proposition:
            for a in pending:
                store.conn.execute(
                    "UPDATE asserts SET status='void', note=?, judged_at=? WHERE id=?",
                    ((("superseded by %s" % nk) if not a.get("note") else
                      "%s [superseded by %s]" % (a["note"], nk)), now_iso(), int(a["id"])),
                )
            voided = len(pending)
        else:
            for a in pending:
                store.conn.execute(
                    "UPDATE asserts SET key=?, migrated_from=COALESCE(migrated_from, ?)"
                    " WHERE id=?", (nk, key, int(a["id"])))
            migrated = len(pending)
        # 修订影响：从旧版本沿 forward 语义边给下游留一条 open impact。
        created_impacts = impact.propagate(
            store, key, "revised", "revise:%s->%s" % (key, nk))
    return {
        "key": key, "new_key": nk, "node": node,
        "asserts_migrated": migrated, "asserts_voided": voided,
        "impacts": created_impacts,
    }
