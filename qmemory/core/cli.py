# -*- coding: utf-8 -*-
"""qmemory 命令行入口。

常用：
    qmemory init
    qmemory add "claim" --trigger "词1|词2" --as-of 2026-12-30 --falsified-by "…"
    qmemory search "问题"
    qmemory use KEY --outcome accepted
    qmemory revise KEY --new-claim "…" --note "…"
    qmemory verify
    qmemory stat
    qmemory emerge
    qmemory audit
    qmemory export --dir memory
    qmemory ui -o ui/index.html
    qmemory bench
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
from pathlib import Path

from . import (__version__, archive, audit, bench, bundle, calibration, config, emerge,
               embeddings, export, feedback, gate, graph, impact, ingest, jobs, ledger_ui,
               recall, report, review, revise, score, scopes, trail, ui, verify, mcp, sync)
from .store import (EVIDENCE_STANCES, SOURCE_GRADES, SOURCE_KINDS,
                    OUTCOME_VALUES, SchemaUpgradeRequired, Store)
from .util import now_iso, pct

ROOT = Path(__file__).resolve().parent.parent.parent   # qmemory/core/cli.py → 项目根


# ── 辅助 ────────────────────────────────────────────────────
_OPENED: list = []


def _open(args) -> Store:
    st = Store(config.resolve_db(getattr(args, "db", None)))
    _OPENED.append(st)
    return st


def _close_all() -> None:
    while _OPENED:
        try:
            _OPENED.pop().close()
        except Exception:  # noqa: BLE001
            pass


def _jout(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def _default_path(rel: str) -> str:
    if Path(rel).exists():
        return rel
    return str(ROOT / rel)


def _write_gate_last(db_path, query: str, text: str, scopes_list=None) -> None:
    """回合记忆栏数据：上一轮 gate 的注入文本 + hash 快照（0.3 ③）。"""
    if not db_path or str(db_path) == ":memory:":
        return
    try:
        from .util import sha1_short
        p = Path(str(db_path)).parent / "gate_last.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({
            "ts": now_iso(), "query": (query or "")[:200], "text": text,
            "chars": len(text), "scopes": scopes_list or ["project"],
            "sha": sha1_short(text, 12),
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass


# ── 各子命令 ────────────────────────────────────────────────
def cmd_init(args) -> int:
    if not getattr(args, "db", None):
        sj = scopes.init_project(os.getcwd(), domain=getattr(args, "domain", None))
        print("✅ 项目域：id=%s（%s）" % (sj.get("id"), os.path.join(os.getcwd(), ".qmemory")))
        try:
            scopes.register_project(os.getcwd(), domain=sj.get("id"), title=sj.get("title"))
        except Exception as e:  # noqa: BLE001
            print("⚠ 项目注册表未写入：%s" % e)
    st = _open(args)
    _ensure_scope_kind(st, "project")
    c = st.counts()
    print("✅ qMemory 已就绪：%s" % st.path)
    print("   schema v%s ｜ 节点 %d ｜ 边 %d" % (st.schema_version(), c["nodes"], c["edges"]))
    st.close()
    return 0


def _ensure_scope_kind(store, kind: str) -> None:
    """QM-54：给库写 meta.scope_kind（audit 的 scope-mismatch 靠它才活）。"""
    try:
        if store.meta_get("scope_kind") is None:
            store.meta_set("scope_kind", kind)
    except Exception:  # noqa: BLE001
        pass


def _open_scope_store(args):
    """按 --scope 选**写入库**（QM-53）。

    project / default → 当前项目库；shared / profile → 用户级库；
    harness[:<id>] → ~/.qmemory/harness/<id>.db（id 缺省取 QMEMORY_HARNESS）。
    """
    sc = (getattr(args, "scope", None) or "default").strip()
    if sc in ("default", "project"):
        st = _open(args)
        _ensure_scope_kind(st, "project")
        return st, "project"
    if sc in ("shared", "profile"):
        p = config.home_dir() / ("%s.db" % sc)
        st = Store(p)
        _OPENED.append(st)
        _ensure_scope_kind(st, sc)
        return st, sc
    if sc == "harness" or sc.startswith("harness:"):
        hid = sc.split(":", 1)[1].strip() if ":" in sc else (config.harness_id() or "")
        if not hid:
            raise ValueError("--scope harness 需要 QMEMORY_HARNESS 或写 harness:<id>")
        p = config.harness_db(hid)
        st = Store(p)
        _OPENED.append(st)
        _ensure_scope_kind(st, "harness:" + hid)
        return st, "harness:" + hid
    raise ValueError("未知 --scope：%r（project / shared / profile / harness:<id>）" % sc)


def cmd_add(args) -> int:
    st, scope_val = _open_scope_store(args)
    res = revise.remember(
        st, args.claim, key=args.key, kind=args.kind, title=args.title, body=args.body,
        trigger=args.trigger, tags=args.tags, entities=args.entities, as_of=args.as_of,
        falsified_by=args.falsified_by, scope=scope_val, allow_missing=args.no_falsified,
        confidence=args.confidence,
    )
    n = res["node"]
    if not getattr(args, "json", False):
        print("✅ 写入 %s（kind=%s · stage=%s · scope=%s · escape=%d）" % (
            n["key"], n["kind"], n["stage"], scope_val, n.get("escape_flag") or 0))
        print("   库：%s" % st.path)
        print("   claim: %s" % n["claim"])
        if res["escape"]:
            print("   ⚠ 逃生阀：缺 as_of / falsified_by（已记 escape=1 留痕）")
        for c in res["conflicts"]:
            print("   ⚠ 相似节点 %s（%.2f）%s —— 若冲突请 qmemory revise" % (
                c["key"], c["similarity"], c["claim"]))
    graph.refresh(st)
    trail.append(st.path, "add", key=n["key"], scope=scope_val)
    st.close()
    if getattr(args, "json", False):
        _jout({"ok": True, "data": res, "error": None})
    return 0


def cmd_get(args) -> int:
    st = _open(args)
    n = st.node_get(args.key)
    full = bool(getattr(args, "full", False))
    payload = None
    if n is not None and full:
        imps = {}
        for x in (impact.list_impacts(st, open_only=False, source=args.key)
                  + impact.list_impacts(st, open_only=False, target=args.key)):
            imps[x["id"]] = x
        payload = {
            "node": n,
            "edges": st.edge_list(key=args.key),
            "asserts": st.assert_list(key=args.key),
            "reviews": review.review_list(st, key=args.key),
            "impacts": sorted(imps.values(), key=lambda x: x["id"], reverse=True),
            "evidence": st.evidence_list(node_key=args.key),
        }
        _src = {}
        for _e in payload["evidence"]:
            _s = st.source_get(_e["source_id"])
            if _s is not None:
                _src[_s["id"]] = _s
        payload["sources"] = list(_src.values())
    st.close()
    if n is None:
        print("❌ 没有这个 key：%s" % args.key)
        return 1
    if full:
        assert payload is not None
        if args.json:
            _jout(payload)
        else:
            print("节点：%s ｜ verdict=%s ｜ confidence=%s" % (
                n["key"], n.get("verdict"), n.get("confidence")))
            print("边 %d ｜ 断言 %d ｜ 复核 %d ｜ 影响 %d" % (
                len(payload["edges"]), len(payload["asserts"]),
                len(payload["reviews"]), len(payload["impacts"])))
        return 0
    if args.json:
        _jout(n)
    else:
        for k in ("key", "kind", "stage", "verdict", "as_of", "falsified_by",
                  "hits", "shown", "rejected", "revise_count", "brightness", "stars",
                  "supersedes", "superseded_by", "confidence"):
            print("%-14s %s" % (k, n.get(k)))
        print("%-14s %s" % ("title", n.get("title")))
        print("%-14s %s" % ("claim", n.get("claim")))
        if n.get("body"):
            print("%-14s %s" % ("body", n.get("body")))
    return 0


def cmd_search(args) -> int:
    scs = getattr(args, "scopes", None)
    emb = embeddings.get_embedder()
    if scs:
        resolved = scopes.resolve(os.getcwd(), scopes=scs)
        parts = scopes.open_scopes(resolved)
        per_rows = []
        try:
            for kind, st in parts:
                rr = recall.recall(st, args.query, k=args.k, include_inactive=args.all,
                                   record_shown=not args.no_shown,
                                   scope=scopes.allowed_scope(kind), embedder=emb)
                per_rows.append((kind, rr))
        finally:
            scopes.close_scopes(parts)
        # QM-56：跨域合并走加权 RRF（与 gate 同一函数），不再按 raw score 排
        rows = []
        for rrf_score, kind, r in scopes.rrf_merge(per_rows, k=args.k):
            d = dict(r)
            d["domain"] = kind
            d["rrf"] = round(rrf_score, 6)
            rows.append(d)
    else:
        st = _open(args)
        rows = recall.recall(st, args.query, k=args.k, include_inactive=args.all,
                             record_shown=not args.no_shown, embedder=emb)
        st.close()
    if args.json:
        _jout(rows)
        return 0
    if not rows:
        print("没有命中：%s" % args.query)
        return 0
    for i, r in enumerate(rows, 1):
        print("%d. %s %.4f  [%s] %s  %s" % (
            i, "★" * int(r.get("stars") or 1), r["score"], r["kind"], r["key"],
            (r.get("title") or "")))
        print("   %s" % (r.get("claim") or ""))
    return 0


def cmd_use(args) -> int:
    st = _open(args)
    right = None if args.right is None else (args.right == "true")
    r = feedback.use(st, args.key, args.outcome, right=right, purpose=args.purpose)
    n = st.node_get(args.key) or {}
    if not getattr(args, "json", False):
        print("✅ use #%s：%s %s（hits=%s rejected=%s）" % (
            r["id"], args.key, args.outcome, n.get("hits"), n.get("rejected")))
    graph.refresh(st)
    trail.append(st.path, "use", key=args.key, outcome=args.outcome)
    st.close()
    if getattr(args, "json", False):
        _json_ok(r)
    return 0


def cmd_judge(args) -> int:
    st = _open(args)
    row = feedback.judge(st, args.use_id, args.verdict == "right")
    st.close()
    if row is None:
        print("❌ 没有这条 use：#%s" % args.use_id)
        return 1
    print("✅ use #%s 判为 %s" % (row["id"], "对" if row["right"] == 1 else "错"))
    return 0


def cmd_link(args) -> int:
    st = _open(args)
    for k in (args.a, args.b):
        if st.node_get(k) is None:
            raise KeyError("节点不存在：%s" % k)
    e = st.edge_add(args.a, args.b, args.rel, kind4=args.kind4, strength=args.strength,
                    evidence=args.evidence, cross_validate=args.cross_validate,
                    direction="forward")
    print("✅ 边 #%s：%s -[%s/%s]-> %s（strength %s · weight %.4f）" % (
        e["id"], e["a"], e["rel"], e["kind4"], e["b"], e["strength"], e["weight"]))
    graph.refresh(st)
    st.close()
    if args.rel == "supports":
        print("   确认方向：%s 支持 %s → %s 依赖 %s 的支持" % (args.a, args.b, args.b, args.a))
    elif args.rel == "applies":
        print("   确认方向：%s 适用于 %s → %s 依赖 %s 的适用性" % (args.a, args.b, args.b, args.a))
    elif args.rel == "migrates":
        print("   确认方向：%s 迁移到 %s → %s 依赖 %s 的迁移" % (args.a, args.b, args.b, args.a))
    elif args.rel == "contradicts":
        print("   确认方向：%s 与 %s 矛盾（影响只传 1 跳）" % (args.a, args.b))
    else:
        print("   确认方向：%s -[%s]-> %s（非影响传播关系）" % (args.a, args.rel, args.b))
    return 0


def cmd_edges(args) -> int:
    st = _open(args)
    rows = st.edge_list(key=args.key)
    st.close()
    if args.json:
        _jout(rows)
        return 0
    if not rows:
        print("（没有边）")
        return 0
    for e in rows:
        print("#%s %s -[%s/%s, %s]-> %s  strength=%s weight=%.4f  %s" % (
            e["id"], e["a"], e["rel"], e["kind4"], e.get("direction"), e["b"], e["strength"], e["weight"],
            e.get("evidence") or ""))
    return 0


def cmd_revise(args) -> int:
    st = _open(args)
    r = revise.revise(st, args.key, note=args.note, new_claim=args.new_claim,
                      new_key=args.new_key, new_proposition=args.new_proposition,
                      confidence=args.confidence, as_of=getattr(args, "as_of", None),
                      falsified_by=getattr(args, "falsified_by", None))
    graph.refresh(st)
    trail.append(st.path, "revise", key=args.key, new_key=r.get("new_key"))
    st.close()
    if not args.json:
        if r["new_key"]:
            print("✅ 修订：%s → 新版本 %s（旧版 stage=superseded；pending asserts 迁移 %d / 作废 %d）" % (
                r["key"], r["new_key"], r.get("asserts_migrated", 0), r.get("asserts_voided", 0)))
        else:
            print("✅ 已追加修订注记：%s（revise_count=%s）" % (r["key"], r["node"]["revise_count"]))
    if args.json:
        _jout({"ok": True, "data": r, "error": None})
    return 0


def cmd_assert(args) -> int:
    st = _open(args)
    try:
        if args.assert_cmd == "add":
            aid = verify.add_assertion(st, args.text, args.due, key=args.key, group=args.group)
            print("✅ 断言 #%d 已加：due %s" % (aid, args.due))
        elif args.assert_cmd == "list":
            rows = verify.due_assertions(st) if args.due else st.assert_list()
            if args.json:
                _jout(rows)
            else:
                if not rows:
                    print("（没有断言）")
                for a in rows:
                    print("#%s [%s] due %s %s%s" % (
                        a["id"], a["status"], a["due"], a["text"],
                        ("（key=%s）" % a["key"]) if a.get("key") else ""))
        elif args.assert_cmd == "judge":
            row = verify.judge_assertion(st, args.id, args.status, note=args.note)
            graph.refresh(st)
            trail.append(st.path, "assert.judge", id=args.id, status=args.status)
            print("✅ 断言 #%s 判为 %s%s" % (
                row["id"], row["status"], ("（回写节点 verdict）" if row.get("key") else "")))
    finally:
        st.close()
    return 0


def cmd_verify(args) -> int:
    st = _open(args)
    rep = verify.report(st, today=args.today, ttl_days=args.ttl_days)
    st.close()
    if args.json:
        _jout(rep)
        return 0
    print("dsh-qMemory · 验证体检（%s · TTL %d 天）" % (rep["today"], rep["ttl_days"]))
    print("断言：pending %(pending)d / true %(true)d / false %(false)d / void %(void)d" % rep["asserts"])
    print("节点：pending %(pending)d / supported %(supported)d / falsified %(falsified)d" % rep["verdicts"])
    if rep["due"]:
        print("\n到期断言（%d）：" % rep["due_count"])
        for a in rep["due"]:
            print("  #%s due %s  %s%s" % (a["id"], a["due"], a["text"],
                                          ("  ↔ %s" % a["key"]) if a.get("key") else ""))
    else:
        print("\n没有到期断言。")
    if rep["stale"]:
        print("\n过期未复员（%d）：" % rep["stale_count"])
        for n in rep["stale"][:20]:
            print("  %s  as_of %s  %s" % (n["key"], n.get("as_of"), n.get("title") or ""))
    else:
        print("没有过期未复员节点。")
    return 0


def cmd_refresh(args) -> int:
    st = _open(args)
    r = graph.refresh(st, today=args.today)
    st.close()
    print("✅ 刷新：节点 %(nodes)d ｜ 边 %(edges)d ｜ max_hits %(max_hits)s ｜ "
          "max_degree %(max_degree)s ｜ max_brightness %(max_brightness)s" % r)
    return 0


def cmd_emerge(args) -> int:
    st = _open(args)
    if args.action == "accept":
        if args.cid is None:
            raise ValueError("accept 需要候选 id")
        c = emerge.accept(st, args.cid)
        print("✅ 候选 #%s 已接受（人点头）= %s" % (c["id"], c["payload"]))
    elif args.action == "dismiss":
        if args.cid is None:
            raise ValueError("dismiss 需要候选 id")
        c = emerge.dismiss(st, args.cid)
        print("✅ 候选 #%s 已忽略" % c["id"])
    else:
        r = emerge.scan(st, min_brightness=args.min_brightness)
        print("涌现扫描：新增候选 %(new)d ｜ open %(open)d" % r)
        for c in st.cand_list(status="open"):
            print("  #%s [%s] %s  %s" % (
                c["id"], c["kind"], ",".join(c["payload"].get("keys") or []),
                c["payload"].get("why") or ""))
    st.close()
    return 0


def cmd_stat(args) -> int:
    st = _open(args)
    rep = score.report(st, today=args.today)
    st.close()
    if args.json:
        _jout(rep)
        return 0
    c = rep["counts"]
    print("dsh-qMemory · 量化总览（%s）" % rep["today"])
    print("节点 %(nodes)d ｜ 边 %(edges)d ｜ 采用 %(uses)d ｜ 断言 %(asserts)d ｜ "
          "候选 %(candidates)d ｜ 审计发现 %(findings)d" % c)
    print("星图健康度 %s" % ("—" if rep["health"] is None else "%.3f" % rep["health"]))
    print("  = %s" % rep["health_formula"])
    print("")
    print("%-16s %-10s %s" % ("指标", "值", "口径"))
    for name, m in rep["metrics"].items():
        if score.METRICS.get(name, {}).get("kind") == "count":
            shown = "—" if m["value"] is None else "%d" % int(m["value"])
        elif score.METRICS.get(name, {}).get("kind") == "score":
            shown = "—" if m["value"] is None else "%.3f" % float(m["value"])
        elif name == "edge_density":
            shown = "—" if m["value"] is None else "%.2f" % m["value"]
        else:
            shown = pct(m["value"])
        print("%-16s %-10s %s" % (m["label"], shown, m["formula"]))
    for name, m in rep["extras"].items():
        print("%-16s %-10s %s" % (m["label"], pct(m["value"]), m["formula"]))
    return 0


def cmd_audit(args) -> int:
    st = _open(args)
    try:
        if args.action == "list":
            rows = st.finding_list(status=None) if args.all else st.finding_list(status="open")
            if args.json:
                _jout(rows)
            else:
                if not rows:
                    print("（没有审计发现）")
                for f in rows:
                    print("[%s/%s] %s  %s" % (f["level"], f["status"], f["rule"], f["detail"]))
            return 0
        if args.action == "waive":
            if not args.fid:
                raise ValueError("waive 需要 finding id")
            f = st.finding_set_status(args.fid, "waived")
            print("✅ 已豁免 finding %s（%s）" % (f["fid"], f["rule"]))
            return 0
        extra = None
        if getattr(args, "all_scopes", False):
            extra = []
            for it in scopes.resolve(os.getcwd(), scopes="all"):
                if str(it["path"]) != str(st.path):
                    try:
                        extra.append((it["kind"], Store(it["path"], readonly=True)))
                    except Exception:  # noqa: BLE001
                        pass
        r = audit.run(st, today=args.today, ttl_days=args.ttl_days, extra_stores=extra)
        r["open_impacts"] = impact.open_count(st)
        for _k, s2 in (extra or []):
            try:
                s2.close()
            except Exception:  # noqa: BLE001
                pass
        if args.json:
            _jout(r)
        else:
            print("审计完成：%d 条发现（error %d / warn %d / info %d）" % (
                r["total"], r["by_level"]["error"], r["by_level"]["warn"], r["by_level"]["info"]))
            for rule, level, detail in r["findings"]:
                print("  [%s] %s  %s" % (level, rule, detail))
            print("当前 open 发现：%s" % audit.summary(st)["open"])
        return 0
    finally:
        st.close()


def cmd_export(args) -> int:
    st = _open(args)
    r = export.export_markdown(st, args.dir, today=args.today)
    st.close()
    print("✅ 已导出 %(nodes)d 个节点、%(sources)d 个来源、%(evidence)d 条证据 → %(dir)s" % r)
    print("   索引：%(index)s" % r)
    return 0


def cmd_import(args) -> int:
    st = _open(args)
    r = export.import_markdown(st, args.dir)
    st.close()
    print("✅ 回灌：节点 +%(added)d / ~%(updated)d / 跳过 %(skipped)d ｜ "
          "来源 +%(sources_created)d / 已有 %(sources_existing)d ｜ "
          "证据 +%(evidence_created)d / 已有 %(evidence_existing)d（%(dir)s）" % r)
    return 0


def cmd_ui(args) -> int:
    st = _open(args)
    p = ui.write(st, args.out, today=args.today)
    st.close()
    print("✅ 星图已生成：%s（浏览器直接打开）" % p)
    return 0


def cmd_bench(args) -> int:
    corpus = args.corpus or _default_path("bench/corpus.jsonl")
    golden = args.golden or _default_path("bench/golden.jsonl")
    res = bench.run(corpus, golden)
    if args.json:
        _jout(res)
    else:
        print(bench.format_table(res))
    if args.out:
        bench.write_markdown(res, args.out)
        print("已写入 %s" % args.out)
    # QM-08：把 recall@k（recall@3）缓存进 meta，`qmemory stat` 才有值可show
    try:
        st = _open(args)
        st.meta_set("recall_at_k", res.get("recall_at_k"))
        st.close()
    except Exception:  # noqa: BLE001
        pass
    return 0


def cmd_promote(args) -> int:
    """提升到用户级域（shared / profile），origin 记来源（QM-24）。"""
    st = _open(args)
    try:
        r = scopes.promote(st, args.key, args.to)
    finally:
        st.close()
    print("✅ promote %s → %s 域：%s（origin=%s；来源 %d / 证据 %d）" % (
        args.key, args.to, r["target"], r["origin"], r["sources"], r["evidence"]))
    return 0


def cmd_projects(args) -> int:
    action = getattr(args, "project_cmd", None) or "list"
    if action == "add":
        if not getattr(args, "path", None):
            raise ValueError("projects add 需要项目目录")
        r = scopes.register_project(args.path, title=getattr(args, "title", None))
        if getattr(args, "json", False):
            _json_ok(r)
        else:
            print("✅ 已注册项目：%s（%s）" % (r["title"], r["root"]))
        return 0
    rows = scopes.list_projects()
    if getattr(args, "json", False):
        _json_ok(rows)
    else:
        if not rows:
            print("（还没有注册项目；在项目里运行 qmemory init）")
        for r in rows:
            print("%s  %s  %s  %s" % (
                r["pid"], r["domain_id"], r["title"],
                r["db_path"] if r["exists"] else "（库不存在）"))
    return 0


def cmd_gate(args) -> int:
    cwd = getattr(args, "cwd", None)
    harness = getattr(args, "harness", None)
    scs = getattr(args, "scopes", None)
    if cwd or harness or scs:
        resolved = scopes.resolve(cwd or os.getcwd(), scopes=scs, harness=harness)
        if scs:
            # QM-61：显式 --scopes 就按它来（不因为「必须含 project」被挡成空）
            if not resolved:
                return 0
        elif not resolved or not any(r["kind"] == "project" for r in resolved):
            # 默认路径：没接入的项目（没有 project 域）→ 静默，别因为 ~/.qmemory 有 shared/profile 就注入
            return 0
        parts = scopes.open_scopes(resolved)
        try:
            txt, meta = gate.turn_scoped_meta(
                parts, args.query, k=getattr(args, "k", None),
                max_tokens=getattr(args, "max_tokens", None))
            # QM-55：gate_last 永远写项目域（resolved 顺序里 harness 在 project 前面，别写错）
            proj = next((r for r in resolved if r["kind"] == "project"), None)
            if proj is not None:
                _write_gate_last(proj["path"], args.query, txt,
                                 [r["kind"] for r in resolved])
        finally:
            scopes.close_scopes(parts)
        if getattr(args, "json", False):
            _json_ok({"text": txt, "metadata": meta})
        else:
            print(txt)
        return 0
    st = _open(args)
    txt, meta = gate.turn_scoped_meta(
        [("project", st)], args.query, k=args.k,
        max_tokens=getattr(args, "max_tokens", None))
    _write_gate_last(st.path, args.query, txt, ["project"])
    if getattr(args, "json", False):
        _json_ok({"text": txt, "metadata": meta})
    else:
        print(txt)
    st.close()
    return 0


def cmd_last(args) -> int:
    """回合记忆栏：看上一轮 gate 注入了什么（.qmemory/gate_last.json）。"""
    st = _open(args)
    p = Path(str(st.path)).parent / "gate_last.json"
    st.close()
    if not p.exists():
        print("（还没有 gate 记录）")
        return 0
    d = json.loads(p.read_text(encoding="utf-8"))
    if args.json:
        _jout(d)
    else:
        print("# %s  ｜ scope=%s ｜ %s 字" % (d.get("ts"), ",".join(d.get("scopes") or []),
                                              d.get("chars")))
        print(d.get("text") or "")
    return 0


def cmd_job(args) -> int:
    """定时任务 / 派蜂（0.4）—— jobs 不进 nodes。"""
    st = _open(args)
    db = st.path
    try:
        if args.action == "add":
            if not args.name or not args.when or not args.do:
                raise ValueError("job add 需要：name --when \"daily 08:30\" --do verify")
            j = jobs.add(db, args.name, args.when, args.do)
            print("✅ job %s：%s ［%s］→ %s" % (j["id"], j["name"], j["when"], j["cmd"]))
        elif args.action == "list":
            js = jobs.list_jobs(db)
            if not js:
                print("（没有 job）")
            for j in js:
                print("%s  %s  %s  → %s  %s" % (
                    j["id"], "on " if j.get("active", True) else "off", j["name"],
                    j["cmd"], j.get("when")))
        elif args.action == "tick":
            r = jobs.tick(db, dry=args.dry)
            ran = r.get("ran") or []
            print("job tick：跑了 %d 个%s" % (len(ran), ("（跳过：%s）" % r["skipped"]) if r.get("skipped") else ""))
            for x in ran:
                print("  [%s] %s %s ms" % (x["status"], x["name"], x["ms"]))
        elif args.action == "log":
            rows = jobs.runs(db, jid=args.job, n=args.n)
            if not rows:
                print("（没有执行记录）")
            for r in rows:
                print("%s  [%s] %s  %sms  %s" % (
                    r.get("ts"), r.get("status"), r.get("name"), r.get("ms"), r.get("detail") or ""))
        elif args.action in ("pause", "resume"):
            if not args.job:
                raise ValueError("%s 需要 job id" % args.action)
            row = jobs.set_active(db, args.job, args.action == "resume")
            print("❌ 没有这个 job：%s" % args.job if row is None else
                  "✅ job %s → %s" % (args.job, "resume" if args.action == "resume" else "pause"))
        elif args.action == "fanout":
            if not args.task:
                raise ValueError("fanout 需要 --task \"...\"")
            fx = jobs.fanout(db, args.task, targets=args.targets or 1,
                             budget=args.budget or "")
            print("✅ 派蜂请求已落盘：%s（targets=%d）" % (fx["file"], fx["targets"]))
        elif args.action == "fanout-list":
            for f in jobs.fanout_list(db):
                print("%s  [%s] %s  targets=%s" % (f.get("id"), f.get("status"),
                                                    f.get("task"), f.get("targets")))
    finally:
        st.close()
    return 0


def cmd_serve(args) -> int:
    """（0.5）本地管理台：qmemory serve → http://127.0.0.1:8765/"""
    from . import admin
    if not getattr(args, "db", None):
        try:
            root = config.find_project_root(getattr(args, "cwd", None) or os.getcwd())
            if root is not None:
                scopes.register_project(root)
        except Exception:  # noqa: BLE001
            pass
    scope_list = None
    if getattr(args, "scopes", None):
        scope_list = scopes.resolve(getattr(args, "cwd", None) or os.getcwd(),
                                    scopes=args.scopes)
    return admin.serve(
        db_path=config.resolve_db(getattr(args, "db", None)),
        host=getattr(args, "host", None) or "127.0.0.1",
        port=int(getattr(args, "port", 8765)),
        readonly=bool(getattr(args, "read_only", False)),
        token=getattr(args, "token", None),
        cwd=getattr(args, "cwd", None) or os.getcwd(),
        open_browser=bool(getattr(args, "open", False)),
        detach=bool(getattr(args, "detach", False)),
        stop=bool(getattr(args, "stop", False)),
        scope_list=scope_list,
    )


def cmd_demo(args) -> int:
    """公开 demo：加载包内脱敏 SQL，启动独立管理台（不注册项目）。"""
    from ..demo import DEMO_SQL, DEMO_VERSION
    from . import admin

    db_path = (
        Path(args.db).expanduser()
        if getattr(args, "db", None)
        else config.home_dir() / "demo" / "demo.db"
    )
    host = getattr(args, "host", None) or "127.0.0.1"
    port = int(getattr(args, "port", 8767))

    if getattr(args, "stop", False):
        return admin.serve(
            db_path=db_path, host=host, port=port, stop=True,
            stop_hint="qmemory demo --stop",
        )

    reset = bool(getattr(args, "reset", False))
    reused = False
    if not reset and db_path.exists():
        try:
            con = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
            row = con.execute("SELECT value FROM meta WHERE key='demo_version'").fetchone()
            con.close()
            reused = bool(row and str(row[0]) == DEMO_VERSION)
        except sqlite3.Error:
            reused = False

    if reused:
        print("ℹ demo 已就绪 v%s：%s" % (DEMO_VERSION, db_path))
    else:
        if not DEMO_SQL.is_file():
            print("❌ demo SQL 不存在：%s" % DEMO_SQL, file=sys.stderr)
            return 1
        db_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = db_path.with_name(db_path.name + ".loading")
        try:
            if tmp.exists():
                tmp.unlink()
            con = sqlite3.connect(tmp)
            try:
                con.executescript(DEMO_SQL.read_text(encoding="utf-8"))
                con.commit()
            finally:
                con.close()
            for suffix in ("-wal", "-shm"):
                side = Path(str(db_path) + suffix)
                if side.exists():
                    side.unlink()
            tmp.replace(db_path)
        except Exception as e:  # noqa: BLE001
            try:
                if tmp.exists():
                    tmp.unlink()
            except OSError:
                pass
            print("❌ 加载 demo 失败：%s" % e, file=sys.stderr)
            return 1
        print("✅ 已加载 demo v%s：%s" % (DEMO_VERSION, db_path))

    if getattr(args, "prepare_only", False):
        try:
            con = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
            counts = {
                table: con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                for table in ("nodes", "edges", "uses", "asserts")
            }
            con.close()
        except sqlite3.Error:
            counts = {}
        print("   节点 %s · 边 %s · 采用 %s · 断言 %s" % (
            counts.get("nodes", "?"), counts.get("edges", "?"),
            counts.get("uses", "?"), counts.get("asserts", "?"),
        ))
        return 0

    return admin.serve(
        db_path=db_path,
        host=host,
        port=port,
        readonly=bool(getattr(args, "read_only", False)),
        token=getattr(args, "token", None),
        cwd=getattr(args, "cwd", None) or os.getcwd(),
        open_browser=not getattr(args, "no_open", False) and not getattr(args, "detach", False),
        detach=bool(getattr(args, "detach", False)),
        stop=False,
        stop_hint="qmemory demo --stop",
    )


def cmd_domains(args) -> int:
    """列出四层域：project（当前）/ shared / profile / harness。"""
    home = config.home_dir()
    print("home：%s" % home)
    root = config.find_project_root(os.getcwd())
    rows = []
    if root is not None:
        p = config.resolve_db(cwd=str(root))
        rows.append(("project", p))
    for kind in ("shared", "profile"):
        p = home / ("%s.db" % kind)
        if p.exists():
            rows.append((kind, p))
    hdir = home / "harness"
    if hdir.is_dir():
        for p in sorted(hdir.glob("*.db")):
            rows.append(("harness:%s" % p.stem, p))
    if not rows:
        print("（还没有任何域：先 qmemory init）")
        return 0
    for kind, p in rows:
        try:
            st = Store(p, readonly=True)
            c = st.counts()
            st.close()
            print("%-16s %s  节点 %d · 边 %d" % (kind, p, c["nodes"], c["edges"]))
        except Exception as e:  # noqa: BLE001
            print("%-16s %s  （打不开：%s）" % (kind, p, e))
    return 0


def cmd_migrate_scope(args) -> int:
    """0.2 → 0.3：scope='default' 归一成 'project'；--move 把 shared/profile 行搬到用户级库。"""
    st = _open(args)
    n1 = 0
    for n in st.node_list():
        if (n.get("scope") or "default") == "default":
            st.node_update(n["key"], scope="project")
            n1 += 1
    moved = {"shared": 0, "profile": 0}
    if getattr(args, "move", False):
        for n in list(st.node_list()):
            sc = n.get("scope")
            if sc not in moved:
                continue
            target = config.home_dir() / ("%s.db" % sc)
            ts = Store(target)
            _ensure_scope_kind(ts, sc)
            ts.node_put(
                n["key"], n["claim"], kind=n["kind"], title=n["title"], body=n["body"],
                trigger=n["trigger"], tags=n["tags"], entities=n["entities"],
                stage=n["stage"], as_of=n["as_of"], falsified_by=n["falsified_by"],
                verdict=n["verdict"], scope=sc, supersedes=n["supersedes"],
            )
            ts.close()
            st.conn.execute("DELETE FROM edges WHERE a=? OR b=?", (n["key"], n["key"]))
            st.conn.execute("DELETE FROM nodes WHERE key=?", (n["key"],))
            moved[sc] += 1
        st.conn.commit()
    _ensure_scope_kind(st, "project")
    st.close()
    print("migrate-scope：default→project %d 条；搬到用户级库 shared %d / profile %d" % (
        n1, moved["shared"], moved["profile"]))
    return 0


def cmd_brief(args) -> int:
    # QM-63：brief 是读侧入口，项目还没有 .qmemory 项目域时不要为了它建空库。
    # 显式 --db 仍允许创建；插件只传 cwd，不传 --db。
    if not getattr(args, "db", None) and config.find_project_root(os.getcwd()) is None:
        return 0
    st = _open(args)
    txt, meta = gate.brief_meta(st)
    if getattr(args, "json", False):
        _json_ok({"text": txt, "metadata": meta})
    else:
        print(txt)
    st.close()
    return 0


def _json_ok(data) -> None:
    _jout({"ok": True, "data": data, "error": None})


def cmd_review(args) -> int:
    st = _open(args)
    try:
        res = review.apply_review(
            st, args.key, args.decision, evidence=args.evidence,
            assert_id=args.assert_id, due_after=args.due_after, note=args.note,
            actor=args.actor, requested_by=args.requested_by,
            request_id=args.request_id, confidence_after=args.confidence_after,
            today=args.today, max_impact_depth=args.impact_depth)
        trail.append(st.path, "review", key=args.key, decision=args.decision,
                     review_id=(res.get("review") or {}).get("id"),
                     actor=args.actor, requested_by=args.requested_by,
                     request_id=args.request_id)
    finally:
        st.close()
    if args.json:
        _json_ok(res)
    else:
        r = res["review"] or {}
        print("✅ 复核 #%s：%s %s（%s → %s）" % (
            r.get("id"), args.key, args.decision, r.get("previous_verdict"),
            r.get("next_verdict")))
        if res.get("impacts"):
            print("   新影响：%d 条（下游：%s）" % (
                len(res["impacts"]),
                ", ".join(sorted({x.get("target_key") or "" for x in res["impacts"]}))))
        if res.get("impacts_closed"):
            print("   自动收口 impacts：%d 条" % res["impacts_closed"])
        if res.get("duplicate"):
            print("   （request_id 幂等：返回已有复核）")
    return 0


def cmd_review_queue(args) -> int:
    st = _open(args)
    rep = review.review_queue(st, today=args.today, ttl_days=args.ttl_days)
    st.close()
    if args.json:
        _json_ok(rep)
        return 0
    c = rep["counts"]
    print("复核队列（%s）共 %d：open impacts %d ｜ 到期断言 %d ｜ stale 节点 %d ｜ 孤儿断言 %d" % (
        rep["today"], c["total"], c["open_impacts"], c["due_asserts"],
        c["stale_nodes"], c["orphaned_asserts"]))
    for group, label in (("open_impacts", "open impacts"), ("due_asserts", "到期断言"),
                         ("stale_nodes", "stale 节点"), ("orphaned_asserts", "孤儿断言")):
        if rep[group]:
            print("\n%s（%d）：" % (label, len(rep[group])))
            for x in rep[group]:
                if group == "open_impacts":
                    print("  #%s %s → %s  %s depth=%s" % (
                        x.get("id"), x.get("source_key"), x.get("target_key"),
                        x.get("reason"), x.get("depth")))
                elif group == "due_asserts":
                    print("  #%s due %s  %s%s" % (
                        x.get("id"), x.get("due"), x.get("text"),
                        (" ↔ %s" % x.get("key")) if x.get("key") else ""))
                elif group == "stale_nodes":
                    print("  %s  as_of %s  %s" % (
                        x.get("key"), x.get("as_of"), x.get("title") or ""))
                else:
                    print("  #%s key %s due %s  %s" % (
                        x.get("id"), x.get("key"), x.get("due"), x.get("text")))
    return 0


def cmd_impact(args) -> int:
    st = _open(args)
    try:
        if args.impact_cmd == "resolve":
            if args.id is None:
                raise ValueError("impact resolve 需要 id")
            r = impact.resolve(st, args.id, args.status, note=args.note, by=args.by)
            trail.append(st.path, "impact.resolve", id=args.id, status=args.status)
            if args.json:
                _json_ok(r)
            else:
                print("✅ impact #%s → %s（%s）" % (r["id"], r["status"], r.get("resolved_by")))
            return 0
        open_only = not args.all
        rows = impact.list_impacts(
            st, open_only=open_only, target=args.target, source=args.source,
            limit=args.limit)
    finally:
        st.close()
    if args.json:
        _json_ok(rows)
        return 0
    if not rows:
        print("（没有 impacts）")
        return 0
    for x in rows:
        print("#%s %s → %s  reason=%s status=%s depth=%s source_ref=%s" % (
            x.get("id"), x.get("source_key"), x.get("target_key"), x.get("reason"),
            x.get("status"), x.get("depth"), x.get("source_ref")))
    return 0


def cmd_report(args) -> int:
    st = _open(args)
    try:
        rep = report.build_report(
            st, key=args.key, scope=args.scope, since=args.since,
            until=args.until, as_of=args.as_of, redact=args.redact)
        trail.append(st.path, "report", key=args.key or "",
                     since=args.since or "", format=args.format or "md")
    finally:
        st.close()
    fmt = (args.format or ("json" if args.json else "md")).lower()
    if fmt == "json":
        _jout(rep)
    else:
        print(report.render_markdown(rep))
    return 0


def cmd_calibration(args) -> int:
    st = _open(args)
    rep = calibration.report(st)
    st.close()
    if args.json:
        _json_ok(rep)
        return 0
    print("置信度校准：n=%s ｜ Brier=%s ｜ ECE=%s ｜ 平均置信度=%s ｜ 实际支持率=%s" % (
        rep["n"],
        "—" if rep["brier"] is None else "%.3f" % rep["brier"],
        "—" if rep["ece"] is None else "%.3f" % rep["ece"],
        "—" if rep["avg_confidence"] is None else "%.2f" % rep["avg_confidence"],
        "—" if rep["outcome_rate"] is None else "%.2f" % rep["outcome_rate"]))
    print("口径：%s" % rep["formula"])
    for b in rep["bins"]:
        if not b["n"]:
            continue
        print("  [%.1f, %.1f] n=%d  置信度均值=%.2f  支持率=%.2f  gap=%.2f" % (
            b["lo"], b["hi"], b["n"], b["avg_confidence"], b["outcome_rate"], b["gap"]))
    if not rep["n"]:
        print("  （还没有可校准样本：先 review supported/falsified 并写 --confidence-after）")
    return 0


def cmd_archive(args) -> int:
    st = _open(args)
    n = archive.archive(st, args.key, reason=getattr(args, "reason", "") or "")
    trail.append(st.path, "archive", key=args.key, reason=n.get("archive_reason"))
    st.close()
    if args.json:
        _json_ok(n)
    else:
        print("✅ 已归档 %s（stage=retired；archive_reason=%s）" % (
            n["key"], n.get("archive_reason")))
    return 0


def cmd_delete(args) -> int:
    st = _open(args)
    n = archive.soft_delete(st, args.key, reason=getattr(args, "reason", "") or "")
    trail.append(st.path, "delete", key=args.key, reason=n.get("archive_reason"))
    st.close()
    if args.json:
        _json_ok(n)
    else:
        print("✅ 已软删除 %s（留痕；reviews/impacts/asserts 保留；可 restore）" % n["key"])
    return 0


def cmd_restore(args) -> int:
    st = _open(args)
    n = archive.restore(st, args.key)
    trail.append(st.path, "restore", key=args.key)
    st.close()
    if args.json:
        _json_ok(n)
    else:
        print("✅ 已恢复 %s（stage=active）" % n["key"])
    return 0


def cmd_ledger(args) -> int:
    st = _open(args)
    p = ledger_ui.write(st, args.out)
    st.close()
    print("✅ 判断台账页已生成：%s（离线单文件）" % p)
    return 0


def cmd_mcp(args) -> int:
    st = _open(args)
    try:
        return mcp.serve(st, allow_write=bool(getattr(args, "allow_write", False)))
    finally:
        st.close()


def cmd_bundle(args) -> int:
    st = _open(args)
    try:
        if args.bundle_cmd == "export":
            r = bundle.export_bundle(st, args.out)
            trail.append(st.path, "bundle.export", path=r["path"], sha256=r["sha256"])
            print("✅ bundle 已导出：%s（sha256=%s…）" % (r["path"], r["sha256"][:12]))
        else:
            r = bundle.import_bundle(st, args.in_path, merge=bool(args.merge))
            trail.append(st.path, "bundle.import", path=r["path"], sha256=r["sha256"])
            print("✅ bundle 已导入：%s（merge=%s）" % (r["path"], bool(args.merge)))
    finally:
        st.close()
    return 0


def _sync_token(args) -> str:
    tok = (getattr(args, "token", None) or os.environ.get("QMEMORY_SYNC_TOKEN") or "").strip()
    if not tok:
        raise ValueError("同步需要 token（--token 或 QMEMORY_SYNC_TOKEN）")
    return tok


def cmd_sync(args) -> int:
    tok = _sync_token(args)
    if args.sync_cmd == "serve":
        data_dir = args.data_dir or str(config.home_dir() / "sync")
        return sync.serve(data_dir, host=args.host, port=args.port, token=tok,
                          tls_cert=args.tls_cert, tls_key=args.tls_key)
    st = _open(args)
    try:
        if args.sync_cmd == "push":
            r = sync.push(st, args.url, tok, args.name,
                          cafile=args.cafile, insecure=args.insecure,
                          force=bool(args.force))
            trail.append(st.path, "sync.push", url=args.url, name=args.name,
                         sha256=r.get("sha256"))
        elif args.sync_cmd == "pull":
            r = sync.pull(st, args.url, tok, args.name, merge=bool(args.merge),
                          cafile=args.cafile, insecure=args.insecure)
            trail.append(st.path, "sync.pull", url=args.url, name=args.name,
                         sha256=r.get("sha256"), merge=bool(args.merge))
        else:
            r = sync.status(st, args.url, tok, args.name,
                            cafile=args.cafile, insecure=args.insecure)
    finally:
        st.close()
    if getattr(args, "json", False):
        _json_ok(r)
    elif args.sync_cmd == "status":
        print("sync %s：%s（local=%s remote=%s）" % (
            args.name, "一致" if r.get("in_sync") else "不一致",
            (r.get("local_sha256") or "—")[:12], (r.get("remote_sha256") or "—")[:12]))
    else:
        print("✅ sync %s：%s（sha256=%s…）" % (
            args.sync_cmd, args.name, (r.get("sha256") or "—")[:12]))
    return 0


def cmd_trail(args) -> int:
    dbp = config.resolve_db(getattr(args, "db", None))
    if args.trail_cmd == "verify":
        r = trail.verify_chain(str(dbp))
        if args.json:
            _json_ok(r)
        else:
            print("审计链：%s（%d 条%s）" % (
                "完整" if r["ok"] else "损坏", r["n"],
                "" if r["ok"] else "，断点在第 %s 行" % r["broken_at"]))
        return 0 if r["ok"] else 1
    rows = trail.tail(str(dbp), n=int(args.n))
    if args.json:
        _json_ok(rows)
    else:
        if not rows:
            print("（还没有审计台账）")
        for x in rows:
            print("%s %s %s" % (x.get("ts"), x.get("action"),
                                " ".join("%s=%s" % (k, v) for k, v in x.items()
                                         if k not in ("ts", "action", "prev", "sha"))))
    return 0


def cmd_source(args) -> int:
    st = _open(args)
    try:
        if getattr(args, "source_cmd", None) == "add":
            content = args.content
            if args.file:
                content = Path(args.file).read_text(encoding="utf-8")
            sid, created = st.source_add(
                title=args.title, kind=args.kind, publisher=args.publisher,
                url=args.url, published_at=args.published_at, grade=args.grade,
                tags=args.tags, content=content)
            src = st.source_get(sid)
            trail.append(st.path, "source.add", id=sid, title=args.title,
                         kind=(src or {}).get("kind"))
            if args.json:
                _json_ok({"id": sid, "created": created, "source": src})
            else:
                print("%s source #%s：%s（kind=%s · grade=%s）" % (
                    "✅ 新增" if created else "已有", sid, args.title,
                    (src or {}).get("kind"), (src or {}).get("grade")))
            return 0
        rows = st.source_list(kind=getattr(args, "kind", None),
                              grade=getattr(args, "grade", None),
                              limit=getattr(args, "limit", 500))
        if args.json:
            _json_ok(rows)
        else:
            if not rows:
                print("（没有来源）")
            for r in rows:
                print("#%s [%s/%s] %s  %s" % (
                    r["id"], r["grade"], r["kind"], r["title"], r.get("publisher") or ""))
        return 0
    finally:
        st.close()


def cmd_evidence(args) -> int:
    st = _open(args)
    try:
        if getattr(args, "evidence_cmd", None) == "add":
            eid, created = st.evidence_add(
                args.node, args.source, stance=args.stance, quote=args.quote,
                locator=args.locator, weight=args.weight, note=args.note)
            trail.append(st.path, "evidence.add", id=eid, node=args.node,
                         source_id=args.source, stance=args.stance)
            if args.json:
                _json_ok({"id": eid, "created": created, "evidence": st.evidence_get(eid)})
            else:
                print("%s evidence #%s：%s ↔ source #%s（%s）" % (
                    "✅ 新增" if created else "已有", eid, args.node, args.source,
                    args.stance))
            return 0
        rows = st.evidence_list(
            node_key=getattr(args, "node", None),
            source_id=getattr(args, "source", None),
            stance=getattr(args, "stance", None),
            limit=getattr(args, "limit", 500))
        if args.json:
            _json_ok(rows)
        else:
            if not rows:
                print("（没有证据）")
            for r in rows:
                print("#%s %s ↔ source #%s %s  %s" % (
                    r["id"], r["node_key"], r["source_id"], r["stance"],
                    r.get("source_title") or ""))
        return 0
    finally:
        st.close()


def cmd_outcome(args) -> int:
    st = _open(args)
    try:
        if getattr(args, "outcome_cmd", None) == "add":
            ch = None
            if getattr(args, "catalyst_hit", None) is not None:
                ch = args.catalyst_hit == "true"
            oid, created = st.outcome_add(
                args.key, horizon=args.horizon, evaluated_at=args.evaluated_at,
                outcome=args.outcome, return_pct=args.return_pct,
                benchmark_return_pct=args.benchmark_pct, alpha_pct=args.alpha_pct,
                max_drawdown_pct=args.max_drawdown_pct, catalyst_hit=ch,
                note=args.note, source_id=args.source)
            trail.append(st.path, "outcome.add", id=oid, node=args.key,
                         outcome=args.outcome)
            if args.json:
                _json_ok({"id": oid, "created": created, "outcome": st.outcome_get(oid)})
            else:
                print("%s outcome #%s：%s（%s）" % (
                    "✅ 新增" if created else "已有", oid, args.key, args.outcome))
            return 0
        rows = st.outcome_list(
            node_key=getattr(args, "node", None), horizon=getattr(args, "horizon", None),
            limit=getattr(args, "limit", 500))
        if args.json:
            _json_ok(rows)
        else:
            if not rows:
                print("（没有结果）")
            for r in rows:
                print("#%s %s [%s] %s ｜ ret=%s ｜ bench=%s ｜ alpha=%s ｜ %s" % (
                    r["id"], r["node_key"], r["horizon"], r["outcome"],
                    r.get("return_pct"), r.get("benchmark_return_pct"),
                    r.get("alpha_pct"), r.get("evaluated_at")))
        return 0
    finally:
        st.close()


def cmd_ingest(args) -> int:
    st = _open(args)
    try:
        r = ingest.import_jsonl(st, args.path)
        trail.append(st.path, "ingest", path=args.path, sources=r["sources_created"],
                     evidence=r["evidence_created"], errors=r["errors"])
    finally:
        st.close()
    if args.json:
        _json_ok(r)
    else:
        print("摄取完成：%s 行 → sources +%d（已有 %d）／evidence +%d（已有 %d）／errors %d" % (
            r["lines"], r["sources_created"], r["sources_existing"],
            r["evidence_created"], r["evidence_existing"], r["errors"]))
        for e in r.get("error_detail") or []:
            print("  line %s: %s" % (e.get("line"), e.get("error")))
    return 0


# ── 解析器 ──────────────────────────────────────────────────
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="qmemory",
        description="dsh-qMemory —— 会自我校验、可量化的项目内记忆星图（MIT）",
    )
    p.add_argument("--db", default=None, help="SQLite 路径（默认项目内 .qmemory/qMemory.db）")
    p.add_argument("--version", action="version", version="dsh-qmemory " + __version__)

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--db", default=argparse.SUPPRESS, help="SQLite 路径")

    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("init", parents=[common], help="初始化项目内记忆库（写 .qmemory/scope.json）")
    sp.add_argument("--domain", help="项目域 id（写进 .qmemory/scope.json）")
    sp.set_defaults(func=cmd_init)

    sp = sub.add_parser("add", parents=[common], help="写一条知识（必填 as_of + falsified_by）")
    sp.add_argument("claim")
    sp.add_argument("--key")
    sp.add_argument("--kind", default="judgment")
    sp.add_argument("--title")
    sp.add_argument("--body")
    sp.add_argument("--trigger", help="触发词，用 | 或逗号分隔")
    sp.add_argument("--tags", default="")
    sp.add_argument("--entities", default="")
    sp.add_argument("--as-of")
    sp.add_argument("--falsified-by")
    sp.add_argument("--scope", default="default")
    sp.add_argument("--confidence", type=float, default=None, help="主观置信度 0..1（不参与亮度/检索）")
    sp.add_argument("--no-falsified", action="store_true", help="逃生阀：允许缺 as_of/falsified_by（留痕）")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_add)

    sp = sub.add_parser("get", parents=[common], help="看一条知识")
    sp.add_argument("key")
    sp.add_argument("--json", action="store_true")
    sp.add_argument("--full", action="store_true", help="含 edges/asserts/reviews/impacts（0.6 工具用）")
    sp.set_defaults(func=cmd_get)

    sp = sub.add_parser("search", parents=[common], help="多信号检索（只记 shown，不涨 hits）")
    sp.add_argument("query")
    sp.add_argument("-k", type=int, default=6)
    sp.add_argument("--all", action="store_true", help="含 superseded / retired")
    sp.add_argument("--no-shown", action="store_true")
    sp.add_argument("--scopes", help="跨域检索：project,shared,profile,harness（或 all）")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_search)

    sp = sub.add_parser("use", parents=[common], help="记一次采用（accepted / rejected）")
    sp.add_argument("key")
    sp.add_argument("--outcome", choices=["accepted", "rejected"], default="accepted")
    sp.add_argument("--right", choices=["true", "false"], default=None)
    sp.add_argument("--purpose", default="")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_use)

    sp = sub.add_parser("judge", parents=[common], help="给某次采用判对错")
    sp.add_argument("use_id", type=int)
    sp.add_argument("verdict", choices=["right", "wrong"])
    sp.set_defaults(func=cmd_judge)

    sp = sub.add_parser("link", parents=[common], help="加一条边（四类边：semantic/tension/pending/cooccur）")
    sp.add_argument("a")
    sp.add_argument("b")
    sp.add_argument("--rel", default="relates")
    sp.add_argument("--kind4", choices=list(graph.KIND4_WEIGHT), default=None)
    sp.add_argument("--strength", type=float, default=3.0)
    sp.add_argument("--cross-validate", type=int, default=1)
    sp.add_argument("--evidence", default="")
    sp.set_defaults(func=cmd_link)

    sp = sub.add_parser("edges", parents=[common], help="列边")
    sp.add_argument("--key")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_edges)

    sp = sub.add_parser("revise", parents=[common], help="修订：note 追加 或 new-claim 出新版本")
    sp.add_argument("key")
    sp.add_argument("--note", default="")
    sp.add_argument("--new-claim", default=None)
    sp.add_argument("--new-key", default=None)
    sp.add_argument("--new-proposition", action="store_true",
                    help="换命题：旧版本 pending asserts 置 void（默认是迁移到新版本）")
    sp.add_argument("--confidence", type=float, default=None)
    sp.add_argument("--as-of", default=None)
    sp.add_argument("--falsified-by", default=None)
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_revise)

    sp = sub.add_parser("assert", parents=[common], help="断言：add / list / judge")
    asub = sp.add_subparsers(dest="assert_cmd", required=True)
    a1 = asub.add_parser("add", parents=[common])
    a1.add_argument("text")
    a1.add_argument("--due", required=True)
    a1.add_argument("--key")
    a1.add_argument("--group", default="default")
    a2 = asub.add_parser("list", parents=[common])
    a2.add_argument("--due", action="store_true")
    a2.add_argument("--json", action="store_true")
    a3 = asub.add_parser("judge", parents=[common])
    a3.add_argument("id", type=int)
    a3.add_argument("status", choices=["true", "false", "void"])
    a3.add_argument("--note", default="")
    sp.set_defaults(func=cmd_assert)

    sp = sub.add_parser("verify", parents=[common], help="验证体检：到期断言 + 过期未复员")
    sp.add_argument("--today")
    sp.add_argument("--ttl-days", type=int, default=score.DEFAULT_TTL_DAYS)
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_verify)

    sp = sub.add_parser("refresh", parents=[common], help="重算亮度 / 边权 / 星等")
    sp.add_argument("--today")
    sp.set_defaults(func=cmd_refresh)

    sp = sub.add_parser("emerge", parents=[common], help="涌现：scan（默认）/ accept <id> / dismiss <id>")
    sp.add_argument("action", nargs="?", choices=["scan", "accept", "dismiss"], default="scan")
    sp.add_argument("cid", nargs="?", type=int)
    sp.add_argument("--min-brightness", type=float, default=0.5)
    sp.set_defaults(func=cmd_emerge)

    sp = sub.add_parser("stat", parents=[common], help="量化总览（每指标带口径）")
    sp.add_argument("--today")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_stat)

    sp = sub.add_parser("audit", parents=[common], help="审计：run（默认）/ list / waive <fid>")
    sp.add_argument("action", nargs="?", choices=["run", "list", "waive"], default="run")
    sp.add_argument("fid", nargs="?")
    sp.add_argument("--all", action="store_true", help="list 时含 fixed / waived")
    sp.add_argument("--ttl-days", type=int, default=score.DEFAULT_TTL_DAYS)
    sp.add_argument("--today")
    sp.add_argument("--all-scopes", action="store_true", help="同时跑跨域同名 key 检查")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_audit)

    sp = sub.add_parser("export", parents=[common], help="兼容：导出 memory/ Markdown 视图（管理/迁移用 DB/UI/bundle）")
    sp.add_argument("--dir", default="memory")
    sp.add_argument("--today")
    sp.set_defaults(func=cmd_export)

    sp = sub.add_parser("import", parents=[common], help="兼容：从 memory/ Markdown 视图回灌 DB")
    sp.add_argument("--dir", default="memory")
    sp.set_defaults(func=cmd_import)

    sp = sub.add_parser("ui", parents=[common], help="生成静态 HTML 星图")
    sp.add_argument("-o", "--out", default="ui/index.html")
    sp.add_argument("--today")
    sp.set_defaults(func=cmd_ui)

    sp = sub.add_parser("bench", parents=[common], help="跑 benchmark：recall@k / MRR")
    sp.add_argument("--corpus")
    sp.add_argument("--golden")
    sp.add_argument("--out", help="把结果写成 markdown 文件")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_bench)

    sp = sub.add_parser("gate", parents=[common], help="（插件用）本轮「回想 + 规则」文本")
    sp.add_argument("query", nargs="?", default="")
    sp.add_argument("-k", type=int, default=None)
    sp.add_argument("--cwd", help="会话 cwd（按项目路由；不给则用当前目录）")
    sp.add_argument("--harness", help="harness id（dsh/claude-code/…）")
    sp.add_argument("--scopes", help="显式指定读哪些域（project,shared,profile,harness,all）")
    sp.add_argument("--max-tokens", type=int, default=None, help="可选 token 预算（轻量估算）")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_gate)

    sp = sub.add_parser("brief", parents=[common], help="（插件用）会话首轮简报")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_brief)

    sp = sub.add_parser("domains", parents=[common], help="列出四层域：project / shared / profile / harness")
    sp.set_defaults(func=cmd_domains)

    sp = sub.add_parser("projects", parents=[common], help="本机项目注册表：list / add")
    sp.add_argument("--json", action="store_true")
    psub = sp.add_subparsers(dest="project_cmd")
    pl = psub.add_parser("list", parents=[common])
    pl.add_argument("--json", action="store_true")
    pa = psub.add_parser("add", parents=[common])
    pa.add_argument("path")
    pa.add_argument("--title", default=None)
    pa.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_projects)

    sp = sub.add_parser("migrate-scope", parents=[common], help="0.2→0.3：scope='default' → 'project'")
    sp.add_argument("--move", action="store_true", help="把 shared/profile 行搬到用户级库")
    sp.set_defaults(func=cmd_migrate_scope)

    sp = sub.add_parser("promote", parents=[common], help="共享节点到 shared / profile（带来源与证据）")
    sp.add_argument("key")
    sp.add_argument("--to", required=True, choices=["shared", "profile"])
    sp.set_defaults(func=cmd_promote)

    sp = sub.add_parser("last", parents=[common], help="回合记忆栏：上一轮 gate 注入了什么")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_last)

    sp = sub.add_parser("review", parents=[common], help="复核判断（verdict 唯一入口）")
    sp.add_argument("key")
    sp.add_argument("--decision", required=True, choices=list(review.DECISIONS))
    sp.add_argument("--evidence", default="")
    sp.add_argument("--assert", dest="assert_id", type=int, default=None)
    sp.add_argument("--due-after", default=None, help="排期日期 YYYY-MM-DD（不改 asserts.due）")
    sp.add_argument("--note", default="")
    sp.add_argument("--actor", default="user")
    sp.add_argument("--requested-by", default="user")
    sp.add_argument("--request-id", default=None)
    sp.add_argument("--confidence-after", type=float, default=None)
    sp.add_argument("--impact-depth", type=int, default=None)
    sp.add_argument("--today", default=None)
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_review)

    sp = sub.add_parser("review-queue", parents=[common], help="统一复核队列")
    sp.add_argument("--today")
    sp.add_argument("--ttl-days", type=int, default=score.DEFAULT_TTL_DAYS)
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_review_queue)

    sp = sub.add_parser("impact", parents=[common], help="影响列表 / 人工收口")
    isub = sp.add_subparsers(dest="impact_cmd", required=True)
    i1 = isub.add_parser("list", parents=[common])
    i1.add_argument("--open", action="store_true", help="只看 open（默认）")
    i1.add_argument("--all", action="store_true", help="含已关闭历史")
    i1.add_argument("--target")
    i1.add_argument("--source")
    i1.add_argument("--limit", type=int, default=500)
    i1.add_argument("--json", action="store_true")
    i2 = isub.add_parser("resolve", parents=[common])
    i2.add_argument("id", type=int)
    i2.add_argument("--status", choices=["reviewed", "ignored"], required=True)
    i2.add_argument("--note", default="")
    i2.add_argument("--by", default="user")
    i2.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_impact)

    sp = sub.add_parser("report", parents=[common], help="判断台账审计报告（md/json）")
    sp.add_argument("--key")
    sp.add_argument("--scope")
    sp.add_argument("--since")
    sp.add_argument("--until")
    sp.add_argument("--as-of")
    sp.add_argument("--format", choices=["md", "json"], default=None)
    sp.add_argument("--redact", action="store_true")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_report)

    sp = sub.add_parser("calibration", parents=[common], help="置信度校准（Brier/ECE）")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_calibration)

    sp = sub.add_parser("archive", parents=[common], help="归档节点（stage=retired；不再默认检索）")
    sp.add_argument("key")
    sp.add_argument("--reason", default="")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_archive)

    sp = sub.add_parser("restore", parents=[common], help="恢复归档节点到 active")
    sp.add_argument("key")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_restore)

    sp = sub.add_parser("delete", parents=[common], help="软删除节点（留痕，可 restore）")
    sp.add_argument("key")
    sp.add_argument("--reason", default="")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_delete)

    sp = sub.add_parser("ledger", parents=[common], help="生成离线判断台账页（HTML）")
    sp.add_argument("-o", "--out", default="ledger/index.html")
    sp.set_defaults(func=cmd_ledger)

    sp = sub.add_parser("mcp", parents=[common], help="MCP stdio 服务（默认只读；--allow-write 开放写工具）")
    sp.add_argument("--allow-write", action="store_true")
    sp.set_defaults(func=cmd_mcp)

    sp = sub.add_parser("bundle", parents=[common], help="可移植备份 bundle（JSON + SHA-256）")
    bsub = sp.add_subparsers(dest="bundle_cmd", required=True)
    b1 = bsub.add_parser("export", parents=[common])
    b1.add_argument("--out", default="qmemory-bundle.json")
    b2 = bsub.add_parser("import", parents=[common])
    b2.add_argument("--in", dest="in_path", required=True)
    b2.add_argument("--merge", action="store_true")
    sp.set_defaults(func=cmd_bundle)

    sp = sub.add_parser("sync", parents=[common], help="最小在线同步（HTTP + token；默认只绑 127.0.0.1）")
    ssub = sp.add_subparsers(dest="sync_cmd", required=True)
    s1 = ssub.add_parser("serve", parents=[common])
    s1.add_argument("--host", default="127.0.0.1")
    s1.add_argument("--port", type=int, default=8790)
    s1.add_argument("--data-dir", default=None)
    s1.add_argument("--token", default=None)
    s1.add_argument("--tls-cert", default=None)
    s1.add_argument("--tls-key", default=None)
    s2 = ssub.add_parser("push", parents=[common])
    s2.add_argument("url")
    s2.add_argument("--name", required=True)
    s2.add_argument("--token", default=None)
    s2.add_argument("--cafile", default=None)
    s2.add_argument("--insecure", action="store_true")
    s2.add_argument("--force", action="store_true", help="覆盖远端当前版本（跳过冲突检测）")
    s2.add_argument("--json", action="store_true")
    s3 = ssub.add_parser("pull", parents=[common])
    s3.add_argument("url")
    s3.add_argument("--name", required=True)
    s3.add_argument("--token", default=None)
    s3.add_argument("--cafile", default=None)
    s3.add_argument("--insecure", action="store_true")
    s3.add_argument("--merge", action="store_true")
    s3.add_argument("--json", action="store_true")
    s4 = ssub.add_parser("status", parents=[common])
    s4.add_argument("url")
    s4.add_argument("--name", required=True)
    s4.add_argument("--token", default=None)
    s4.add_argument("--cafile", default=None)
    s4.add_argument("--insecure", action="store_true")
    s4.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_sync)

    sp = sub.add_parser("source", parents=[common], help="来源：add / list（投研/学习证据锚点）")
    ssub = sp.add_subparsers(dest="source_cmd", required=True)
    s1 = ssub.add_parser("add", parents=[common])
    s1.add_argument("--title", required=True)
    s1.add_argument("--kind", choices=list(SOURCE_KINDS), default=None)
    s1.add_argument("--publisher", default=None)
    s1.add_argument("--url", default=None)
    s1.add_argument("--published-at", default=None)
    s1.add_argument("--grade", choices=list(SOURCE_GRADES), default=None)
    s1.add_argument("--tags", default=None)
    s1.add_argument("--content", default=None)
    s1.add_argument("--file", default=None)
    s1.add_argument("--json", action="store_true")
    s2 = ssub.add_parser("list", parents=[common])
    s2.add_argument("--kind", choices=list(SOURCE_KINDS), default=None)
    s2.add_argument("--grade", choices=list(SOURCE_GRADES), default=None)
    s2.add_argument("--limit", type=int, default=500)
    s2.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_source)

    sp = sub.add_parser("evidence", parents=[common], help="原文证据绑定：add / list")
    esub = sp.add_subparsers(dest="evidence_cmd", required=True)
    e1 = esub.add_parser("add", parents=[common])
    e1.add_argument("node")
    e1.add_argument("--source", type=int, required=True)
    e1.add_argument("--stance", choices=list(EVIDENCE_STANCES), default="supports")
    e1.add_argument("--quote", default="")
    e1.add_argument("--locator", default=None)
    e1.add_argument("--weight", type=float, default=None)
    e1.add_argument("--note", default=None)
    e1.add_argument("--json", action="store_true")
    e2 = esub.add_parser("list", parents=[common])
    e2.add_argument("--node", default=None)
    e2.add_argument("--source", type=int, default=None)
    e2.add_argument("--stance", choices=list(EVIDENCE_STANCES), default=None)
    e2.add_argument("--limit", type=int, default=500)
    e2.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_evidence)

    sp = sub.add_parser("outcome", parents=[common], help="投研结果/复盘：add / list")
    osub = sp.add_subparsers(dest="outcome_cmd", required=True)
    o1 = osub.add_parser("add", parents=[common])
    o1.add_argument("key")
    o1.add_argument("--outcome", required=True, choices=list(OUTCOME_VALUES))
    o1.add_argument("--horizon", default="1Y")
    o1.add_argument("--evaluated-at", default=None)
    o1.add_argument("--return-pct", type=float, default=None)
    o1.add_argument("--benchmark-pct", type=float, default=None)
    o1.add_argument("--alpha-pct", type=float, default=None)
    o1.add_argument("--max-drawdown-pct", type=float, default=None)
    o1.add_argument("--catalyst-hit", choices=["true", "false"], default=None)
    o1.add_argument("--note", default="")
    o1.add_argument("--source", type=int, default=None)
    o1.add_argument("--json", action="store_true")
    o2 = osub.add_parser("list", parents=[common])
    o2.add_argument("--node", default=None)
    o2.add_argument("--horizon", default=None)
    o2.add_argument("--limit", type=int, default=500)
    o2.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_outcome)

    sp = sub.add_parser("ingest", parents=[common], help="批量摄取 sources/evidence JSONL")
    sp.add_argument("path")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_ingest)

    sp = sub.add_parser("trail", parents=[common], help="审计台账 audit.log：verify / tail")
    tsub = sp.add_subparsers(dest="trail_cmd", required=True)
    t1 = tsub.add_parser("verify", parents=[common])
    t1.add_argument("--json", action="store_true")
    t2 = tsub.add_parser("tail", parents=[common])
    t2.add_argument("-n", type=int, default=20)
    t2.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_trail)

    sp = sub.add_parser("job", parents=[common], help="定时任务 / 派蜂（jobs 不进 nodes）")
    sp.add_argument("action", nargs="?", default="list",
                    choices=["add", "list", "tick", "log", "pause", "resume",
                             "fanout", "fanout-list"])
    sp.add_argument("name", nargs="?")
    sp.add_argument("--when", help="daily 08:30 / weekly 1 09:00")
    sp.add_argument("--do", dest="do", help="verify / refresh / bench / export / gate")
    sp.add_argument("--job", help="job id（log / pause / resume）")
    sp.add_argument("-n", type=int, default=20)
    sp.add_argument("--dry", action="store_true")
    sp.add_argument("--task", help="fanout 的任务")
    sp.add_argument("--targets", type=int, default=1)
    sp.add_argument("--budget", default="")
    sp.set_defaults(func=cmd_job)

    sp = sub.add_parser("serve", parents=[common], help="本地管理台（只绑 127.0.0.1 + token）")
    sp.add_argument("--port", type=int, default=8765)
    sp.add_argument("--host", default="127.0.0.1")
    sp.add_argument("--read-only", action="store_true")
    sp.add_argument("--token", default=None)
    sp.add_argument("--cwd", default=None)
    sp.add_argument("--open", action="store_true")
    sp.add_argument("--detach", action="store_true",
                    help="后台 detached 启动（不挂会话/job；pid 落 .qmemory/serve.pid）")
    sp.add_argument("--stop", action="store_true", help="停掉 --detach 起的那个 serve")
    sp.add_argument("--scopes", default=None,
                    help="多域总览：project,shared,profile,harness,all（总览里每域一张卡）")
    sp.set_defaults(func=cmd_serve)

    sp = sub.add_parser("demo", parents=[common],
                        help="加载脱敏 demo 数据集并打开管理台（独立 ~/.qmemory/demo/demo.db）")
    sp.add_argument("--port", type=int, default=8767, help="默认 8767；占用时自动顺延")
    sp.add_argument("--host", default="127.0.0.1")
    sp.add_argument("--read-only", action="store_true")
    sp.add_argument("--token", default=None)
    sp.add_argument("--reset", action="store_true", help="忽略已有 demo 库，强制重新加载 SQL")
    sp.add_argument("--prepare-only", action="store_true", help="只加载 demo 库，不启动管理台")
    sp.add_argument("--no-open", action="store_true", help="不自动打开浏览器")
    sp.add_argument("--detach", action="store_true", help="后台 detached 启动（不打开浏览器）")
    sp.add_argument("--stop", action="store_true", help="停止 --detach 启动的 demo 管理台")
    sp.set_defaults(func=cmd_demo)

    return p


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args) or 0)
    except SchemaUpgradeRequired as e:
        msg = str(e)
        if getattr(args, "json", False):
            print(json.dumps({"ok": False, "data": None,
                              "error": {"code": "schema_upgrade_required", "message": msg}},
                             ensure_ascii=False))
        else:
            print("❌ %s" % msg, file=sys.stderr)
        return 2
    except (ValueError, KeyError, FileNotFoundError) as e:
        msg = e.args[0] if e.args else str(e)
        code = getattr(e, "code", None) or (
            "not_found" if isinstance(e, (KeyError, FileNotFoundError)) else "invalid_argument")
        if getattr(args, "json", False):
            print(json.dumps({"ok": False, "data": None,
                              "error": {"code": code, "message": msg}},
                             ensure_ascii=False))
        else:
            print("❌ %s" % msg, file=sys.stderr)
        return 2
    except RuntimeError as e:
        msg = str(e)
        if getattr(args, "json", False):
            print(json.dumps({"ok": False, "data": None,
                              "error": {"code": "runtime_error", "message": msg}},
                             ensure_ascii=False))
        else:
            print("❌ %s" % msg, file=sys.stderr)
        return 2
    finally:
        _close_all()


if __name__ == "__main__":
    sys.exit(main())
