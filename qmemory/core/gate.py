# -*- coding: utf-8 -*-
"""给 DSH 插件用的轻量注入口：每轮一条规则 + 一条回想；首轮一条 brief。

约定：输出是**纯文本**，由插件包成自动注入消息（非用户提问）。
- turn(store, query)：本轮的「回想 + 规则」
- brief(store)：会话首轮的一次性简报
"""
from __future__ import annotations

from datetime import date

from . import recall as recall_mod, score, verify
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


def pick_rule(today=None) -> str:
    """按日期确定性轮换一条规则（同一天同一句）。"""
    t = to_date(today) or date.today()
    i = t.toordinal() % len(RULES)
    return "R%02d：%s" % (i + 1, RULES[i])


def turn(store, query: str = "", k: int = 3, today=None) -> str:
    """本轮注入：回想 top-k + 一条规则 + 一行状态。"""
    t = to_date(today) or date.today()
    lines = []
    q = (query or "").strip()
    hits = recall_mod.recall(store, q, k=k, record_shown=True) if q else []
    if hits:
        lines.append("【qMemory 回想】" + q[:60])
        for i, h in enumerate(hits, 1):
            claim = (h.get("claim") or "").replace("\n", " ")
            if len(claim) > 72:
                claim = claim[:72] + "…"
            lines.append("%d. [%s] %s (%.2f) %s" % (i, h.get("kind"), h["key"], h["score"], claim))
    else:
        lines.append("【qMemory 回想】无命中（qMemory 里还没有相关记忆）")
    lines.append(pick_rule(t))
    due = len(verify.due_assertions(store, t))
    c = store.counts()
    lines.append("（记忆 %d · 边 %d · 到期断言 %d · 记法：qmemory search / add / use / verify）" % (
        c["nodes"], c["edges"], due))
    return "\n".join(lines)[:900]


def brief(store, today=None) -> str:
    """会话首轮简报（≤400 字）。"""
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
