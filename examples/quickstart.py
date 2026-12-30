# -*- coding: utf-8 -*-
"""dsh-qMemory 快速上手：建库 → 写 → 连边 → 回想 → 采用 → 断言 → 涌现 → 量化 → 导出 → 星图。

    python examples/quickstart.py
    python examples/quickstart.py --db .qmemory/quickstart.db
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import date, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from qmemory.core import (audit, emerge, export, feedback, gate, graph, recall,  # noqa: E402
                     revise, score, ui, verify)
from qmemory.core.store import Store  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=".qmemory/quickstart.db")
    a = ap.parse_args()

    st = Store(a.db)
    today = date.today().isoformat()

    # ① 写知识：必填 as_of + falsified_by
    revise.remember(st, "PB 分位比绝对市净率更能刻画估值位置", key="demo.pb",
                    title="PB 分位", trigger="PB分位|估值位置|市净率",
                    body="分位回答处在历史什么位置；分母要扣永续债口径。",
                    as_of=today, falsified_by="若 PB 分位与未来一年收益长期无关则证伪")
    revise.remember(st, "主动回忆（testing effect）比重读更有效", key="demo.recall",
                    title="主动回忆", trigger="主动回忆|复习|testing effect",
                    as_of=today, falsified_by="若主动回忆组成绩不高于重读组则证伪")
    revise.remember(st, "创意先用反转：假设相反会发生什么", key="demo.invert",
                    title="反转法", trigger="反转|创意|逆向",
                    as_of=today, falsified_by="若反转法产出被认可方案不高于头脑风暴则证伪")

    # ② 连边（四类边：semantic / tension / pending / cooccur）
    st.edge_add("demo.pb", "demo.recall", "relates", strength=3.0)
    st.edge_add("demo.pb", "demo.invert", "juxtaposes", strength=2.0)
    graph.refresh(st)

    # ③ 回想（展示只加 shown，不涨 hits）
    for r in recall.recall(st, "估值位置 怎么看", k=3):
        print("  回想  %-12s %.3f  %s" % (r["key"], r["score"], r["claim"]))

    # ④ 采用：真被用了才记 use（accepted → hits+1）
    r = feedback.use(st, "demo.pb", "accepted", right=True, purpose="写估值笔记")
    feedback.judge(st, r["id"], True)

    # ⑤ 验证：加一条到期断言
    due = (date.today() - timedelta(days=1)).isoformat()
    aid = verify.add_assertion(st, "PB 分位低的行业一年内跑赢", due, key="demo.pb")
    rep = verify.report(st, today=today)
    print("  验证  到期断言 %d 条（#%s）" % (rep["due_count"], aid))

    # ⑥ 涌现：只落候选，人点头才成星
    print("  涌现 ", emerge.scan(st))

    # ⑦ 量化：6 个指标 + 星图健康度 + 审计
    graph.refresh(st)
    s = score.report(st, today=today)
    print("  量化  健康度 %.3f ｜ 采用率 %s ｜ 边密度 %s" % (
        s["health"] or 0,
        "—" if s["metrics"]["adoption_rate"]["value"] is None
        else "%.1f%%" % (s["metrics"]["adoption_rate"]["value"] * 100),
        "—" if s["metrics"]["edge_density"]["value"] is None
        else "%.2f" % s["metrics"]["edge_density"]["value"]))
    print("  审计 ", audit.summary(st))
    print("  审计 run →", audit.run(st)["total"], "条发现")

    # ⑧ 观察：导出 memory/ + 静态星图
    here = os.path.dirname(a.db) or "."
    out = export.export_markdown(st, os.path.join(here, "memory"), today=today)
    html = ui.write(st, os.path.join(here, "ui", "index.html"), today=today)
    print("  导出  %s（%d 个节点）" % (out["dir"], out["nodes"]))
    print("  星图  %s" % html)

    # ⑨ 插件每轮注入的文本
    print("\n" + gate.turn(st, "估值 怎么看", today=today))
    st.close()
    print("\n✅ quickstart 完成")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
