# -*- coding: utf-8 -*-
"""量化：16 个可复跑指标 + 星图健康度。

每个指标都自带口径公式（METRICS[...]["formula"]）—— 防止「两套口径」：
一个数字只有一处算得出来，写进报告时把公式一起带上。
"""
from __future__ import annotations

from datetime import date

from . import feedback, verify
from .store import OUTCOME_VALUES
from .util import to_date

DEFAULT_TTL_DAYS = 90
BRIGHT_NODE_THRESHOLD = 0.5

METRICS = {
    "recall_at_k": {
        "label": "召回@k",
        "formula": "expect key 出现在 top-k 的题数 / golden 总题数（qmemory bench 计算）",
        "source": "bench",
    },
    "adoption_rate": {
        "label": "采用率",
        "formula": "hits>0 的 judgment 节点数 / 全部 judgment 节点数",
    },
    "use_precision": {
        "label": "采用准确率",
        "formula": "accepted 采用次数 / (accepted + rejected 采用次数)",
    },
    "stale_rate": {
        "label": "过期未复员率",
        "formula": "as_of 早于 TTL 且 verdict=pending 的活跃节点数 / 带 as_of 的活跃节点数",
    },
    "edge_density": {
        "label": "边密度",
        "formula": "edges / nodes（同时给有效边占比 = weight>0 的边 / 全部边）",
    },
    "emergence_conversion": {
        "label": "涌现候选转化率",
        "formula": "accepted 候选 / (accepted + dismissed 候选)",
    },
    "jobs_success_rate": {
        "label": "任务成功率",
        "formula": "runs.jsonl 里 status==ok 的 run 数 / 全部 run 数（0 个 run → None）",
        "source": "jobs",
    },
    "falsifier_coverage": {
        "label": "证伪条件覆盖率",
        "formula": "active/settled judgment 节点中 falsified_by 非空且 as_of 非空的数 / active/settled judgment 节点数",
    },
    "review_on_time_rate": {
        "label": "按期复核率",
        "formula": "status∈{true,false} 且 due 非空的断言中 judged_at[:10] <= 原始 asserts.due 的比例；void 不计",
    },
    "open_impact_count": {
        "label": "未收口影响数",
        "formula": "impacts.status='open' 的行数（越低越好；不是百分比）",
        "kind": "count",
    },
    "overdue_review_count": {
        "label": "待复核队列数",
        "formula": "review_queue(today) 的 total = open_impacts + due_asserts + stale_nodes + orphaned_asserts",
        "kind": "count",
    },
    "confidence_brier": {
        "label": "置信度 Brier",
        "formula": "取当前 verdict∈{supported,falsified} 节点最近一条带 confidence_after 的 supported/falsified review：mean((confidence_after - outcome)^2)，outcome=supported 1 / falsified 0；无样本→None；越低越好",
        "kind": "score",
    },
    "evidence_coverage": {
        "label": "证据覆盖率",
        "formula": "active/settled judgment 节点中至少绑定一条 evidence 的数 / active/settled judgment 节点数",
    },
    "outcome_coverage": {
        "label": "结果覆盖率",
        "formula": "active/settled judgment 节点中至少有一条 outcome 的数 / active/settled judgment 节点数",
    },
    "outcome_hit_rate": {
        "label": "结果命中率",
        "formula": "outcome='hit' 的评估数 / 全部 outcome 评估数（无评估→None）",
    },
    "outcome_avg_alpha": {
        "label": "平均超额收益",
        "formula": "outcomes.alpha_pct 非空值的平均值（百分点；无样本→None）",
        "kind": "score",
    },
}

STAR_HEALTH_FORMULA = (
    "0.4×有效边占比 + 0.3×亮节点占比(brightness≥0.5) + 0.3×(1−过期未复员率)"
)


def metrics(store, today=None, ttl_days: int = DEFAULT_TTL_DAYS) -> dict:
    """算 6 个指标（recall@k 由 bench 另给）。None = 分母为 0，不是 0。"""
    t = to_date(today) or date.today()
    fb = feedback.adoption_stats(store)
    nodes = store.node_list()
    with_as_of = [n for n in nodes if n["stage"] in ("active", "settled") and n.get("as_of")]
    stale = verify.stale_nodes(store, t, ttl_days)
    edges = store.edge_list()
    valid = sum(1 for e in edges if (e.get("weight") or 0) > 0)
    active_nodes = [n for n in nodes if n["stage"] in ("active", "settled")]
    bright = sum(1 for n in active_nodes if (n.get("brightness") or 0) >= BRIGHT_NODE_THRESHOLD)
    judgments = [n for n in active_nodes if n.get("kind") == "judgment"]
    with_falsifier = [
        n for n in judgments
        if str(n.get("falsified_by") or "").strip() and str(n.get("as_of") or "").strip()
    ]
    on_time_asserts = [
        a for a in store.assert_list()
        if a.get("status") in ("true", "false") and str(a.get("due") or "").strip()
    ]
    on_time = sum(
        1 for a in on_time_asserts
        if str(a.get("judged_at") or "")[:10] and str(a["judged_at"])[:10] <= str(a["due"])
    )
    evidence_keys = {
        r[0] for r in store.conn.execute("SELECT DISTINCT node_key FROM evidence").fetchall()}
    outcome_rows = [dict(r) for r in store.conn.execute(
        "SELECT * FROM outcomes").fetchall()]
    outcome_keys = {r["node_key"] for r in outcome_rows}
    outcomes_in_set = [r for r in outcome_rows if r.get("outcome") in OUTCOME_VALUES]
    alphas = [float(r["alpha_pct"]) for r in outcome_rows
              if r.get("alpha_pct") is not None]
    try:
        from . import review as review_mod
        queue = review_mod.review_queue(store, today=t)
        overdue_count = queue["counts"]["total"]
        open_impacts = queue["counts"]["open_impacts"]
    except Exception:  # noqa: BLE001
        overdue_count = None
        open_impacts = None
    try:
        from . import calibration
        cal = calibration.report(store)
    except Exception:  # noqa: BLE001
        cal = {"n": 0, "brier": None, "ece": None, "avg_confidence": None,
               "outcome_rate": None}

    from .emerge import conversion_rate

    # QM-08：recall@k 由 bench 结果缓存进 meta（qmemory bench 写 / stat 读），不再永久为空
    _rk = store.meta_get("recall_at_k")
    try:
        recall_at_k = None if _rk in (None, "") else float(_rk)
    except (TypeError, ValueError):
        recall_at_k = None

    return {
        "recall_at_k": recall_at_k,
        "adoption_rate": fb["adoption_rate"],
        "use_precision": fb["use_precision"],
        "stale_rate": (len(stale) / len(with_as_of)) if with_as_of else None,
        "edge_density": (len(edges) / len(nodes)) if nodes else None,
        "valid_edge_ratio": (valid / len(edges)) if edges else None,
        "emergence_conversion": conversion_rate(store),
        "jobs_success_rate": _jobs_success_rate(store),
        "bright_node_ratio": (bright / len(active_nodes)) if active_nodes else None,
        "falsifier_coverage": (len(with_falsifier) / len(judgments)) if judgments else None,
        "review_on_time_rate": (on_time / len(on_time_asserts)) if on_time_asserts else None,
        "open_impact_count": open_impacts,
        "overdue_review_count": overdue_count,
        "confidence_brier": cal.get("brier"),
        "evidence_coverage": (
            (sum(1 for n in judgments if n["key"] in evidence_keys) / len(judgments))
            if judgments else None),
        "outcome_coverage": (
            (sum(1 for n in judgments if n["key"] in outcome_keys) / len(judgments))
            if judgments else None),
        "outcome_hit_rate": (
            (sum(1 for r in outcomes_in_set if r.get("outcome") == "hit")
             / len(outcomes_in_set)) if outcomes_in_set else None),
        "outcome_avg_alpha": (sum(alphas) / len(alphas)) if alphas else None,
        "_detail": {
            "judgments": fb["judgments"],
            "adopted_nodes": fb["adopted_nodes"],
            "accepted_uses": fb["accepted_uses"],
            "rejected_uses": fb["rejected_uses"],
            "stale_nodes": len(stale),
            "nodes_with_as_of": len(with_as_of),
            "nodes": len(nodes),
            "edges": len(edges),
            "valid_edges": valid,
            "bright_nodes": bright,
            "active_nodes": len(active_nodes),
            "ttl_days": int(ttl_days),
            "today": t.isoformat(),
            "judgments_active": len(judgments),
            "judgments_with_falsifier": len(with_falsifier),
            "reviewed_asserts": len(on_time_asserts),
            "reviewed_on_time": on_time,
            "calibration_n": cal.get("n", 0),
            "calibration_ece": cal.get("ece"),
            "calibration_avg_confidence": cal.get("avg_confidence"),
            "calibration_outcome_rate": cal.get("outcome_rate"),
            "judgments_with_evidence": sum(1 for n in judgments if n["key"] in evidence_keys),
            "judgments_with_outcome": sum(1 for n in judgments if n["key"] in outcome_keys),
            "outcomes": len(outcome_rows),
            "outcome_hits": sum(1 for r in outcomes_in_set if r.get("outcome") == "hit"),
            "outcome_alpha_n": len(alphas),
        },
    }


def _jobs_success_rate(store):
    """QM-40：jobs 成功率也进 METRICS（带 formula）；没磁盘库 / 没 run → None。"""
    try:
        from . import jobs
        return jobs.success_rate(store.path)
    except Exception:  # noqa: BLE001
        return None


def star_health(m: dict) -> float | None:
    """星图健康度 = 0.4×有效边占比 + 0.3×亮节点占比 + 0.3×(1−过期未复员率)。

    QM-09：None 表示「算不出来」，不能当 0（过去会白得 0.3 分）——该项按 0 分计。
    """
    d = m.get("_detail") or {}
    if not d.get("active_nodes"):
        return None
    ver = m.get("valid_edge_ratio") or 0.0
    bright = m.get("bright_node_ratio") or 0.0
    stale = m.get("stale_rate")
    stale_term = 0.0 if stale is None else (1.0 - stale)
    return round(0.4 * ver + 0.3 * bright + 0.3 * stale_term, 4)


def report(store, today=None, ttl_days: int = DEFAULT_TTL_DAYS) -> dict:
    """完整量化报告：值 + 口径 + 明细 + 健康度。"""
    m = metrics(store, today=today, ttl_days=ttl_days)
    detail = m.pop("_detail")
    out = {
        "today": detail["today"],
        "counts": store.counts(),
        "health": star_health({**m, "_detail": detail}),
        "health_formula": STAR_HEALTH_FORMULA,
        "detail": detail,
        "metrics": {},
    }
    for name, meta in METRICS.items():
        out["metrics"][name] = {
            "label": meta["label"],
            "formula": meta["formula"],
            "value": m.get(name),
        }
    # 附带指标（不进 6 项，但报告里可看）
    out["extras"] = {
        "valid_edge_ratio": {"label": "有效边占比", "value": m.get("valid_edge_ratio"),
                             "formula": "weight>0 的边 / 全部边"},
        "bright_node_ratio": {"label": "亮节点占比", "value": m.get("bright_node_ratio"),
                              "formula": "brightness≥%.1f 的活跃节点 / 活跃节点" % BRIGHT_NODE_THRESHOLD},
    }
    return out
