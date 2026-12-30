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
import sys
from pathlib import Path

from . import (__version__, audit, bench, config, emerge, export, feedback, gate,
               graph, recall, revise, score, ui, verify)
from .store import Store
from .util import pct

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


# ── 各子命令 ────────────────────────────────────────────────
def cmd_init(args) -> int:
    st = _open(args)
    c = st.counts()
    print("✅ qMemory 已就绪：%s" % st.path)
    print("   schema v%s ｜ 节点 %d ｜ 边 %d" % (st.schema_version(), c["nodes"], c["edges"]))
    st.close()
    return 0


def cmd_add(args) -> int:
    st = _open(args)
    res = revise.remember(
        st, args.claim, key=args.key, kind=args.kind, title=args.title, body=args.body,
        trigger=args.trigger, tags=args.tags, entities=args.entities, as_of=args.as_of,
        falsified_by=args.falsified_by, scope=args.scope, allow_missing=args.no_falsified,
    )
    n = res["node"]
    print("✅ 写入 %s（kind=%s · stage=%s · escape=%d）" % (
        n["key"], n["kind"], n["stage"], n.get("escape_flag") or 0))
    print("   claim: %s" % n["claim"])
    if res["escape"]:
        print("   ⚠ 逃生阀：缺 as_of / falsified_by（已记 escape=1 留痕）")
    for c in res["conflicts"]:
        print("   ⚠ 相似节点 %s（%.2f）%s —— 若冲突请 qmemory revise" % (
            c["key"], c["similarity"], c["claim"]))
    graph.refresh(st)
    st.close()
    return 0


def cmd_get(args) -> int:
    st = _open(args)
    n = st.node_get(args.key)
    st.close()
    if n is None:
        print("❌ 没有这个 key：%s" % args.key)
        return 1
    if args.json:
        _jout(n)
    else:
        for k in ("key", "kind", "stage", "verdict", "as_of", "falsified_by",
                  "hits", "shown", "rejected", "revise_count", "brightness", "stars",
                  "supersedes", "superseded_by"):
            print("%-14s %s" % (k, n.get(k)))
        print("%-14s %s" % ("title", n.get("title")))
        print("%-14s %s" % ("claim", n.get("claim")))
        if n.get("body"):
            print("%-14s %s" % ("body", n.get("body")))
    return 0


def cmd_search(args) -> int:
    st = _open(args)
    rows = recall.recall(st, args.query, k=args.k, include_inactive=args.all,
                         record_shown=not args.no_shown)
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
    print("✅ use #%s：%s %s（hits=%s rejected=%s）" % (
        r["id"], args.key, args.outcome, n.get("hits"), n.get("rejected")))
    graph.refresh(st)
    st.close()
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
                    evidence=args.evidence, cross_validate=args.cross_validate)
    print("✅ 边 #%s：%s -[%s/%s]-> %s（strength %s · weight %.4f）" % (
        e["id"], e["a"], e["rel"], e["kind4"], e["b"], e["strength"], e["weight"]))
    graph.refresh(st)
    st.close()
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
        print("#%s %s -[%s/%s]-> %s  strength=%s weight=%.4f  %s" % (
            e["id"], e["a"], e["rel"], e["kind4"], e["b"], e["strength"], e["weight"],
            e.get("evidence") or ""))
    return 0


def cmd_revise(args) -> int:
    st = _open(args)
    r = revise.revise(st, args.key, note=args.note, new_claim=args.new_claim,
                      new_key=args.new_key)
    graph.refresh(st)
    st.close()
    if r["new_key"]:
        print("✅ 修订：%s → 新版本 %s（旧版 stage=superseded）" % (r["key"], r["new_key"]))
    else:
        print("✅ 已追加修订注记：%s（revise_count=%s）" % (r["key"], r["node"]["revise_count"]))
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
        print("%-16s %-10s %s" % (m["label"], pct(m["value"]) if name != "edge_density" else (
            "—" if m["value"] is None else "%.2f" % m["value"]), m["formula"]))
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
        r = audit.run(st, today=args.today, ttl_days=args.ttl_days)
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
    print("✅ 已导出 %(nodes)d 个节点 → %(dir)s" % r)
    print("   索引：%(index)s" % r)
    return 0


def cmd_import(args) -> int:
    st = _open(args)
    r = export.import_markdown(st, args.dir)
    st.close()
    print("✅ 回灌：新增 %(added)d ｜ 更新 %(updated)d ｜ 跳过 %(skipped)d（%(dir)s）" % r)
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
    return 0


def cmd_gate(args) -> int:
    st = _open(args)
    print(gate.turn(st, args.query, k=args.k))
    st.close()
    return 0


def cmd_brief(args) -> int:
    st = _open(args)
    print(gate.brief(st))
    st.close()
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

    sp = sub.add_parser("init", parents=[common], help="初始化项目内记忆库")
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
    sp.add_argument("--no-falsified", action="store_true", help="逃生阀：允许缺 as_of/falsified_by（留痕）")
    sp.set_defaults(func=cmd_add)

    sp = sub.add_parser("get", parents=[common], help="看一条知识")
    sp.add_argument("key")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_get)

    sp = sub.add_parser("search", parents=[common], help="多信号检索（只记 shown，不涨 hits）")
    sp.add_argument("query")
    sp.add_argument("-k", type=int, default=6)
    sp.add_argument("--all", action="store_true", help="含 superseded / retired")
    sp.add_argument("--no-shown", action="store_true")
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_search)

    sp = sub.add_parser("use", parents=[common], help="记一次采用（accepted / rejected）")
    sp.add_argument("key")
    sp.add_argument("--outcome", choices=["accepted", "rejected"], default="accepted")
    sp.add_argument("--right", choices=["true", "false"], default=None)
    sp.add_argument("--purpose", default="")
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
    sp.add_argument("--json", action="store_true")
    sp.set_defaults(func=cmd_audit)

    sp = sub.add_parser("export", parents=[common], help="导出 memory/ 观察目录")
    sp.add_argument("--dir", default="memory")
    sp.add_argument("--today")
    sp.set_defaults(func=cmd_export)

    sp = sub.add_parser("import", parents=[common], help="从 memory/ 目录回灌 DB")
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
    sp.add_argument("-k", type=int, default=3)
    sp.set_defaults(func=cmd_gate)

    sp = sub.add_parser("brief", parents=[common], help="（插件用）会话首轮简报")
    sp.set_defaults(func=cmd_brief)

    return p


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args) or 0)
    except (ValueError, KeyError, FileNotFoundError) as e:
        msg = e.args[0] if e.args else str(e)
        print("❌ %s" % msg, file=sys.stderr)
        return 2
    finally:
        _close_all()


if __name__ == "__main__":
    sys.exit(main())
