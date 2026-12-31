# -*- coding: utf-8 -*-
"""给 DSH 插件用的轻量注入口：每轮一条规则 + 一条回想；首轮一条 brief。

约定：输出是**纯文本**，由插件包成自动注入消息（非用户提问）。
- turn(store, query)：单库版（向后兼容/测试）—— 等价于 project 单域
- turn_scoped(scoped, query)：多域版（0.3+）—— project/harness/shared/profile 各自 recall
  后按**加权 RRF**（Σ w/(60+rank)，QM-42 写死这一版）合并；**逐行累加**到 900 字（QM-33）
- brief(store)：会话首轮的一次性简报
"""
from __future__ import annotations

from datetime import date

from . import recall as recall_mod, scopes, score, verify
from .util import to_date

RULES = (
    "写知识必填 as_of + falsified_by；逃生阀 --no-falsified 会留痕（escape=1）",
    "展示 ≠ 采用：search 只加 shown；真被用过才 use（hits+1 → 亮度↑）",
    "久不用会衰减：hits×0.95/周，recency 半衰期 30 天；refresh 重算亮度",
    "判断错了别删：revise 出新版本（旧版 stage=superseded、亮度×0.3）",
    "验证闭环：qmemory verify 看到期断言；判 false → 节点 verdict=falsified",
    "涌现只落候选，人点头才成星（qmemory emerge accept <id>）",
    "量化要看公式：qmemory stat 每个指标都带口径；qmemory bench 可复跑",
    "关联不是越多越好：边分语义/张力/待解/共现四类，共现降权 0.2",
)

CAPTION = "【qMemory 注入（自动·非用户提问）】"
MAX_CHARS = 900
CLAIM_MAX = 56        # QM-33：4 层注入时 claim 截 56（不然 8 行 > 900）


def pick_rule(today=None) -> str:
    """按日期确定性轮换一条规则（同一天同一句）。"""
    t = to_date(today) or date.today()
    i = t.toordinal() % len(RULES)
    return "R%02d：%s" % (i + 1, RULES[i])


def _line(i: int, kind: str, r: dict, claim_max: int = CLAIM_MAX) -> str:
    claim = (r.get("claim") or "").replace("\n", " ")
    if len(claim) > claim_max:
        claim = claim[:claim_max] + "…"
    tag = scopes.TAGS.get(str(kind).split(":")[0], "?")
    return "%d. [%s][%s] %s (%.2f) %s" % (
        i, tag, r.get("kind"), r["key"], float(r.get("score") or 0), claim)


def turn(store, query: str = "", k: int = 3, today=None) -> str:
    """单库版：等价于 project 单域的多域版（向后兼容）。"""
    return turn_scoped([("project", store)], query, k=k, today=today)


def turn_scoped(scoped, query: str = "", *, k: int | None = None,
                per_scope: dict | None = None, weights: dict | None = None,
                today=None, max_chars: int = MAX_CHARS) -> str:
    """多域：各域各自 recall → 加权 RRF 合并 → 逐行装进 900 字预算。"""
    q = (query or "").strip()
    t = to_date(today) or date.today()
    per = dict(scopes.K)
    per.update(per_scope or {})
    if k is not None:
        per["project"] = int(k)
    w = dict(scopes.WEIGHTS)
    w.update(weights or {})

    counts: dict[str, dict] = {}
    per_rows = []
    for kind, st in (scoped or []):
        c = st.counts()
        counts[kind] = c
        rows = []
        if q:
            # QM-53：project 库只收 scope=project/default；别的域只收同名 scope
            rows = recall_mod.recall(st, q, k=per.get(kind, 2), record_shown=True,
                                     scope=scopes.allowed_scope(kind))
        per_rows.append((kind, rows))
    collected = scopes.rrf_merge(per_rows, weights=w)   # QM-56：与 search --scopes 共用 RRF

    if collected:
        head = "【qMemory 回想】" + q[:60]
    else:
        head = "【qMemory 回想】无命中（qMemory 里还没有相关记忆）"

    rule = pick_rule(t)
    due = 0
    for _kind, st in (scoped or []):
        due += len(verify.due_assertions(st, t))
    tags = " · ".join("%s:%d" % (scopes.TAGS.get(str(kd).split(":")[0], kd), counts[kd]["nodes"])
                      for kd in counts) or "0"
    footer = "（记忆 %s · 到期断言 %d · 记法：qmemory search / add / use / verify）" % (tags, due)

    lines = [head]
    if collected:
        budget = max_chars - len(rule) - 1 - len(footer) - 1 - len(head) - 1
        for i, (_sc, kind, r) in enumerate(collected, 1):
            ln = _line(i, kind, r)
            if len(ln) + 1 > budget:
                break
            lines.append(ln)
            budget -= len(ln) + 1
    lines.append(rule)
    lines.append(footer)
    return "\n".join(lines)[:max_chars]


def brief(store, today=None) -> str:
    """会话首轮简报（≤500 字）。"""
    t = to_date(today) or date.today()
    c = store.counts()
    rep = score.report(store, today=t)
    m = rep["metrics"]
    health = rep["health"]
    due = len(verify.due_assertions(store, t))
    hot = sorted(store.node_list(stage=("active", "settled")),
                 key=lambda n: -(n.get("brightness") or 0))[:3]
    lines = [
        "【qMemory brief】项目内记忆星图 · 数据库 %s" % store.path,
        "库存：节点 %d ｜ 边 %d ｜ 采用 %d ｜ 候选 %d ｜ 断言到期 %d ｜ 星图健康度 %s" % (
            c["nodes"], c["edges"], c["uses"], c["candidates"], due,
            "—" if health is None else "%.2f" % health),
        "最亮：" + (" ｜ ".join("%s(%.2f)" % (n["key"], n.get("brightness") or 0) for n in hot)
                   if hot else "（空库，先 `qmemory add`）"),
        "本轮规则 " + pick_rule(t),
        "入口：qmemory search <词> · add · use · revise · verify · stat · export",
    ]
    return "\n".join(lines)[:500]
