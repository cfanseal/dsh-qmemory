# -*- coding: utf-8 -*-
"""memory/ 目录导出与回灌 —— 「知识库纯 DB，memory 目录只是可观察的导出视图」。

- 真源：SQLite（.qmemory/qMemory.db）
- export_markdown：每个节点一个 .md（front matter + claim + body + 边 + 采用记录）+ INDEX.md + _star_map.json
- import_markdown：把 .md 读回 DB（只回灌知识字段，不回灌 hits/shown 这类运行账）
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
    return "\n".join(lines).rstrip() + "\n"


def export_markdown(store, out_dir, *, today=None) -> dict:
    """把全库导出到 out_dir（可观察目录）。返回统计。"""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    nodes = store.node_list()
    for n in nodes:
        # QM-05：文件名带 key 的短 hash → 单射，不同 key 不再撞同一 .md
        if "private" in [x.strip() for x in (n.get("tags") or "").split(",")]:
            continue     # private 标记的节点不出导出视图
        p = out / (safe_filename(n["key"]) + "-" + sha1_short(n["key"], 6) + ".md")
        p.write_text(node_markdown(store, n), encoding="utf-8", newline="\n")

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
        "- 节点 %d ｜ 边 %d ｜ 导出时间 %s" % (len(nodes), len(store.edge_list()), graph._d(today).isoformat()),
        "",
        *rows,
        "",
    ])
    (out / "INDEX.md").write_text(idx, encoding="utf-8", newline="\n")

    # 星图快照（ui / 外部工具可直接读）
    (out / "_star_map.json").write_text(
        json.dumps(graph.star_map(store, today=today), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n")
    return {"dir": str(out), "nodes": len(nodes), "index": str(out / "INDEX.md")}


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
        if st in ("## 边", "## 采用"):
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
    return {"dir": str(src), "added": added, "updated": updated, "skipped": skipped}
