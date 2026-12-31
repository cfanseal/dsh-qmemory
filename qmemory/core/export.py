# -*- coding: utf-8 -*-
"""memory/ 目录导出与回灌 —— 「知识库纯 DB，memory 目录只是可观察的导出视图」。

- 真源：SQLite（.qmemory/qMemory.db）
- export_markdown：每个节点一个 .md（front matter + claim + body + 边 + 证据 + 采用记录）
  + INDEX.md + _star_map.json + sources.jsonl + evidence.jsonl
- import_markdown：把 .md 读回 DB（只回灌知识字段，不回灌 hits/shown 这类运行账）；
  0.10.1 起同时读取 sources.jsonl / evidence.jsonl，恢复来源与证据（QM-79）。
"""
from __future__ import annotations

import json
from pathlib import Path

from . import graph
from .util import safe_filename, sha1_short

FRONT_FIELDS = (
    "key", "kind", "scope", "stage", "verdict", "confidence", "as_of", "falsified_by",
    "tags", "entities", "trigger", "hits", "shown", "rejected", "revise_count",
    "supersedes", "superseded_by", "origin", "brightness", "stars", "created_at", "updated_at",
    "archived_at", "archive_reason",
)


def _fm(v) -> str:
    if v is None:
        return ""
    return str(v).replace("\r", " ").replace("\n", " ")


def node_markdown(store, node: dict) -> str:
    """单个节点的可读导出。"""
    fm = "\n".join("%s: %s" % (k, _fm(node.get(k))) for k in FRONT_FIELDS)
    edges = store.edge_list(key=node["key"])
    lines = ["---", fm, "---", "", "# %s" % (node.get("title") or node["key"]), "",
             (node.get("claim") or "").strip(), ""]
    body = (node.get("body") or "").strip()
    if body:
        lines += ["## Body", "", body, ""]
    if edges:
        lines += ["## 边", ""]
        for e in edges:
            other = e["b"] if e["a"] == node["key"] else e["a"]
            direction = "→" if e["a"] == node["key"] else "←"
            lines.append("- %s %s %s (weight %.3f, strength %s, kind4 %s, direction %s)" % (
                e["rel"], direction, other, float(e.get("weight") or 0),
                e.get("strength"), e.get("kind4"), e.get("direction")))
        lines.append("")
    uses = store.use_list(key=node["key"], limit=20)
    if uses:
        lines += ["## 采用", ""]
        for u in uses:
            lines.append("- %s %s%s" % (
                u.get("used_at"), u.get("outcome"),
                "" if u.get("right") is None else (" · right=%s" % u["right"])))
        lines.append("")
    evidence = store.evidence_list(node_key=node["key"], limit=100000)
    if evidence:
        lines += ["## 证据", ""]
        for e in evidence:
            source_bits = [str(x) for x in (
                e.get("source_kind"), e.get("source_grade"), e.get("source_published_at"))
                if x]
            source_url = e.get("source_url") or ""
            if source_url:
                source_bits.append(source_url)
            lines.append("- [%s] %s（%s）｜ locator=%s ｜ weight=%s" % (
                e.get("stance") or "supports",
                e.get("source_title") or "source #%s" % e.get("source_id"),
                " / ".join(source_bits) or "-",
                e.get("locator") or "-",
                e.get("weight") if e.get("weight") is not None else "-"))
            if e.get("quote"):
                lines.append("  - quote：%s" % str(e["quote"]).replace("\n", " "))
            if e.get("note"):
                lines.append("  - note：%s" % str(e["note"]).replace("\n", " "))
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
        encoding="utf-8", newline="\n")


def _is_private(node: dict) -> bool:
    return "private" in [x.strip() for x in (node.get("tags") or "").split(",")]


def export_markdown(store, out_dir, *, today=None) -> dict:
    """把全库导出到 out_dir（可观察目录）。返回统计。"""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    nodes = store.node_list()
    exported_keys: set[str] = set()
    for n in nodes:
        # QM-05：文件名带 key 的短 hash → 单射，不同 key 不再撞同一 .md
        if _is_private(n):
            continue     # private 标记的节点不出导出视图
        exported_keys.add(n["key"])
        p = out / (safe_filename(n["key"]) + "-" + sha1_short(n["key"], 6) + ".md")
        p.write_text(node_markdown(store, n), encoding="utf-8", newline="\n")

    # QM-79：证据层也要能随 markdown 导出/回灌。节点 md 提供可读证据段；
    # 两个 JSONL sidecar 保存完整字段，import 时据此恢复。（bundle 仍是最完整备份。）
    evidence_rows = []
    for r in store.conn.execute("SELECT * FROM evidence ORDER BY id").fetchall():
        d = dict(r)
        if d["node_key"] in exported_keys:
            evidence_rows.append(d)
    source_rows = [dict(r) for r in store.conn.execute(
        "SELECT * FROM sources ORDER BY id").fetchall()]
    _write_jsonl(out / "sources.jsonl", source_rows)
    _write_jsonl(out / "evidence.jsonl", evidence_rows)

    # INDEX.md
    rows = ["| key | kind | 星等 | 亮度 | hits | verdict | confidence | as_of | 标题 |",
            "|---|---|---:|---:|---:|---|---:|---|---|"]
    for n in sorted(nodes, key=lambda x: (-(x.get("brightness") or 0), x["key"])):
        rows.append("| %s | %s | %s | %.2f | %s | %s | %s | %s | %s |" % (
            n["key"], n["kind"], n.get("stars", 1), float(n.get("brightness") or 0),
            n.get("hits", 0), n.get("verdict"), n.get("confidence"),
            n.get("as_of") or "—",
            (n.get("title") or "").replace("|", "/")))
    idx = "\n".join([
        "# qMemory · memory 导出索引",
        "",
        "> 真源是 SQLite（.qmemory/qMemory.db）；这个目录只是**可观察的导出视图**，可随时用 `qmemory export` 重建。",
        "",
        "- 节点 %d ｜ 边 %d ｜ 来源 %d ｜ 证据 %d ｜ 导出时间 %s" % (
            len(nodes), len(store.edge_list()), len(source_rows), len(evidence_rows),
            graph._d(today).isoformat()),
        "",
        *rows,
        "",
    ])
    (out / "INDEX.md").write_text(idx, encoding="utf-8", newline="\n")

    # 星图快照（ui / 外部工具可直接读）
    (out / "_star_map.json").write_text(
        json.dumps(graph.star_map(store, today=today), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n")
    return {
        "dir": str(out), "nodes": len(nodes), "index": str(out / "INDEX.md"),
        "sources": len(source_rows), "evidence": len(evidence_rows),
    }


def parse_markdown(text: str) -> dict:
    """解析导出的 md：返回 {front, title, claim, body}（边 / 采用 段不回灌）。"""
    s = text.lstrip("\ufeff")
    front: dict = {}
    rest = s
    lines = s.split("\n")
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                for ln in lines[1:i]:
                    if ":" in ln:
                        k, v = ln.split(":", 1)
                        front[k.strip()] = v.strip()
                rest = "\n".join(lines[i + 1:])
                break
    title = None
    claim_lines: list[str] = []
    body_lines: list[str] = []
    mode = "claim"
    for ln in rest.split("\n"):
        st = ln.strip()
        if mode == "claim" and st.startswith("# ") and title is None and not any(x.strip() for x in claim_lines):
            title = st[2:].strip()
            continue
        if st == "## Body":
            mode = "body"
            continue
        if st in ("## 边", "## 采用", "## 证据"):
            mode = "ignore"
            continue
        if mode == "claim":
            claim_lines.append(ln)
        elif mode == "body":
            body_lines.append(ln)
    return {
        "front": front,
        "title": title,
        "claim": "\n".join(claim_lines).strip(),
        "body": "\n".join(body_lines).strip(),
    }


def import_markdown(store, in_dir) -> dict:
    """把 out_dir 里的 md 回灌 DB。已存在 → 更新知识字段；不存在 → 新增。

    不回灌 hits / shown / brightness 这类运行账（它们是 DB 算出来的）。
    有 sources.jsonl / evidence.jsonl 时回灌来源与证据；旧导出没有 sidecar 也正常。
    """
    src = Path(in_dir)
    if not src.is_dir():
        raise FileNotFoundError("目录不存在：%s" % src)
    added = updated = skipped = 0
    for p in sorted(src.glob("*.md")):
        if p.name.upper() == "INDEX.MD":
            continue
        d = parse_markdown(p.read_text(encoding="utf-8"))
        fm = d["front"]
        key = fm.get("key") or p.stem
        if not d["claim"]:
            skipped += 1
            continue
        exists = store.node_get(key) is not None
        try:
            confidence = (float(fm["confidence"])
                          if fm.get("confidence") not in (None, "") else None)
        except (TypeError, ValueError):
            confidence = None
        store.node_put(
            key, d["claim"],
            kind=fm.get("kind") or None,
            title=d.get("title") or None,
            body=d.get("body") if d.get("body") else None,
            trigger=fm.get("trigger") if fm.get("trigger") else None,
            tags=fm.get("tags") if fm.get("tags") else None,
            entities=fm.get("entities") if fm.get("entities") else None,
            stage=fm.get("stage") or None,
            as_of=fm.get("as_of") if fm.get("as_of") else None,
            falsified_by=fm.get("falsified_by") if fm.get("falsified_by") else None,
            verdict=fm.get("verdict") or None,
            scope=fm.get("scope") or None,
            supersedes=fm.get("supersedes") if fm.get("supersedes") else None,
            origin=fm.get("origin") if fm.get("origin") else None,
            confidence=confidence,
            archived_at=fm.get("archived_at") if fm.get("archived_at") else None,
            archive_reason=fm.get("archive_reason") if fm.get("archive_reason") else None,
        )
        if exists:
            updated += 1
        else:
            added += 1
    nsources = dict(
        sources_created=0, sources_existing=0, sources_skipped=0,
        evidence_created=0, evidence_existing=0, evidence_skipped=0)

    def _read_jsonl(path: Path) -> list[dict] | None:
        if not path.is_file():
            return None
        rows: list[dict] = []
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except ValueError as e:
                raise ValueError("%s 第 %s 行不是合法 JSON：%s" % (path.name, lineno, e))
            if isinstance(rec, dict):
                rows.append(rec)
        return rows

    # 先 sources：旧 id → 新 id，evidence 才能跟着映射。
    source_id_map: dict[int, int] = {}
    source_rows = _read_jsonl(src / "sources.jsonl") or []
    for rec in source_rows:
        try:
            old_id = int(rec["id"]) if rec.get("id") is not None else None
            sid, created = store.source_add(
                title=rec.get("title") or "",
                kind=rec.get("kind"),
                publisher=rec.get("publisher"),
                url=rec.get("url"),
                published_at=rec.get("published_at"),
                grade=rec.get("grade"),
                tags=rec.get("tags"),
                content=rec.get("content"),
            )
        except (TypeError, ValueError):
            nsources["sources_skipped"] += 1
            continue
        if old_id is not None:
            source_id_map[old_id] = sid
        if created:
            nsources["sources_created"] += 1
        else:
            nsources["sources_existing"] += 1

    evidence_rows = _read_jsonl(src / "evidence.jsonl") or []
    for rec in evidence_rows:
        old_sid = rec.get("source_id")
        sid = None
        try:
            if old_sid is not None:
                sid = source_id_map.get(int(old_sid))
        except (TypeError, ValueError):
            sid = None
        if sid is None and rec.get("source_url"):
            found = store.source_find(url=str(rec["source_url"]))
            sid = int(found["id"]) if found is not None else None
        node_key = rec.get("node_key") or rec.get("node")
        if not node_key or sid is None:
            nsources["evidence_skipped"] += 1
            continue
        try:
            _, created = store.evidence_add(
                str(node_key), sid,
                stance=rec.get("stance") or "supports",
                quote=rec.get("quote") or "",
                locator=rec.get("locator"),
                weight=rec.get("weight"),
                note=rec.get("note"),
            )
        except (KeyError, TypeError, ValueError):
            nsources["evidence_skipped"] += 1
            continue
        if created:
            nsources["evidence_created"] += 1
        else:
            nsources["evidence_existing"] += 1

    return {
        "dir": str(src), "added": added, "updated": updated, "skipped": skipped,
        **nsources,
    }
