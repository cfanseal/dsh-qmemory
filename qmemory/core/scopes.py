# -*- coding: utf-8 -*-
"""多域（0.3）：profile / shared / project / harness 的解析与打开。

- 域选择：`resolve(cwd, scopes, harness)` → [{'kind','path','id'}]
- 打开：`open_scopes(resolved, readonly=False)` → [(kind, Store)]
- 权重/条数/标签：WEIGHTS / K / TAGS（gate 合并用加权 RRF：Σ w/(60+rank)）

路由（QM-22 修正）：
  * 只有「有 qMemory.db（或 scope.json + 已有 qMemory.db）」的 .qmemory 才算项目域；
  * 打开 DB 之前先 exists —— 不许读路径建空库。
"""
from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path

from . import config
from .store import Store
from .util import now_iso, sha1_short

WEIGHTS = {"project": 1.0, "harness": 0.9, "shared": 0.6, "profile": 0.4}
K = {"project": 3, "harness": 2, "shared": 2, "profile": 1}
TAGS = {"project": "项", "harness": "宿", "shared": "摊", "profile": "我"}
ALL_KINDS = ("project", "harness", "shared", "profile")
PROJECT_REGISTRY = "projects.db"


def read_scope_json(root) -> dict:
    try:
        p = Path(root) / config.DIR_NAME / config.SCOPE_FILE
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}


def resolve(cwd=None, *, scopes=None, harness=None) -> list[dict]:
    """按 cwd 解析该会话该读哪些域（**不打开 / 不创建**任何 DB）。"""
    cwd = cwd if cwd is not None else str(Path.cwd())
    root = config.find_project_root(cwd) if cwd else None
    sj = read_scope_json(root) if root else {}

    if scopes:
        order = [s.strip() for s in str(scopes).split(",") if s.strip()]
        if "all" in order:
            order = list(ALL_KINDS)
    else:
        order = list(sj.get("scopes") or ["project", "harness", "shared", "profile"])
        if "all" in order:
            order = list(ALL_KINDS)

    out: list[dict] = []
    hid = (harness or "").strip().lower() or config.harness_id()
    if "harness" in order and hid:
        p = config.harness_db(hid)
        if p.exists():
            out.append({"kind": "harness", "path": p, "id": hid})
    if "project" in order and root is not None:
        p = root / config.DIR_NAME / config.DB_NAME
        if not p.exists():
            legacy = root / config.DIR_NAME / config.LEGACY_DB_NAME
            if legacy.exists():
                p = legacy
        if p.exists():
            out.append({"kind": "project", "path": p, "id": sj.get("id") or root.name})
    for kind in ("shared", "profile"):
        if kind in order:
            p = config.home_dir() / ("%s.db" % kind)
            if p.exists():
                out.append({"kind": kind, "path": p, "id": kind})
    return out


def open_scopes(resolved, *, readonly: bool = False) -> list[tuple[str, Store]]:
    """把 resolve() 的结果打开成 [(kind, Store)]。"""
    out: list[tuple[str, Store]] = []
    for item in resolved or []:
        try:
            out.append((item["kind"], Store(item["path"], readonly=readonly)))
        except Exception:  # noqa: BLE001
            continue
    return out


def close_scopes(scoped) -> None:
    for _kind, st in scoped or []:
        try:
            st.close()
        except Exception:  # noqa: BLE001
            pass


def init_project(cwd=None, *, domain: str | None = None, scopes=None) -> dict:
    """`qmemory init`：建项目 DB + 写 scope.json（domain 可显式给）。"""
    cwd = cwd if cwd is not None else str(Path.cwd())
    root = Path(cwd).resolve()
    qdir = root / config.DIR_NAME
    qdir.mkdir(parents=True, exist_ok=True)
    scope_file = qdir / config.SCOPE_FILE
    sj = read_scope_json(root)
    if domain:
        sj["id"] = str(domain)
    sj.setdefault("id", root.name)
    sj.setdefault("title", root.name)
    sj.setdefault("scopes", list(scopes) if scopes else ["project", "harness", "shared", "profile"])
    scope_file.write_text(json.dumps(sj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return sj


# ── 本机项目注册表（0.11）───────────────────────────────────
def registry_path() -> Path:
    """~/.qmemory/projects.db —— 只记项目索引，不存知识内容。"""
    return config.home_dir() / PROJECT_REGISTRY


def _registry() -> sqlite3.Connection:
    p = registry_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(p))
    conn.row_factory = sqlite3.Row
    conn.execute(
        "CREATE TABLE IF NOT EXISTS projects("
        " pid TEXT PRIMARY KEY,"
        " domain_id TEXT NOT NULL DEFAULT '',"
        " title TEXT NOT NULL DEFAULT '',"
        " root TEXT NOT NULL,"
        " db_path TEXT NOT NULL UNIQUE,"
        " created_at TEXT,"
        " last_opened_at TEXT)"
    )
    conn.commit()
    return conn


def _project_row(root: Path, title: str | None = None, domain: str | None = None) -> dict:
    sj = read_scope_json(root)
    dom = str(domain or sj.get("id") or root.name)
    qdir = root / config.DIR_NAME
    dbp = qdir / config.DB_NAME
    if not dbp.exists() and (qdir / config.LEGACY_DB_NAME).exists():
        dbp = qdir / config.LEGACY_DB_NAME
    pid = sha1_short(str(root.resolve()), 12)
    return {
        "pid": pid,
        "domain_id": dom,
        "title": str(title or sj.get("title") or dom),
        "root": str(root),
        "db_path": str(dbp),
    }


def register_project(root=None, *, title: str | None = None,
                     domain: str | None = None) -> dict:
    """注册本机项目（可重复调用；按项目根去重）。"""
    r = Path(root or os.getcwd()).expanduser().resolve()
    if not r.is_dir():
        raise ValueError("项目目录不存在：%s" % r)
    row = _project_row(r, title=title, domain=domain)
    now = now_iso()
    conn = _registry()
    try:
        old = conn.execute(
            "SELECT created_at, db_path FROM projects WHERE root=?", (row["root"],)).fetchone()
        if old is not None and old["db_path"] != row["db_path"]:
            # 旧名称 qmemory.db → qMemory.db 迁移后更新索引。
            conn.execute("UPDATE projects SET db_path=? WHERE root=?",
                         (row["db_path"], row["root"]))
        conn.execute(
            "INSERT INTO projects(pid, domain_id, title, root, db_path, created_at, last_opened_at)"
            " VALUES (?,?,?,?,?,?,?)"
            " ON CONFLICT(pid) DO UPDATE SET"
            " domain_id=excluded.domain_id, title=excluded.title, root=excluded.root,"
            " db_path=excluded.db_path, last_opened_at=excluded.last_opened_at",
            (row["pid"], row["domain_id"], row["title"], row["root"], row["db_path"], now, now))
        conn.commit()
    finally:
        conn.close()
    row["created_at"] = now
    row["last_opened_at"] = now
    row["exists"] = Path(row["db_path"]).exists()
    return row


def list_projects() -> list[dict]:
    conn = _registry()
    try:
        rows = [dict(r) for r in conn.execute(
            "SELECT * FROM projects ORDER BY last_opened_at DESC, title").fetchall()]
    finally:
        conn.close()
    for r in rows:
        r["exists"] = Path(r["db_path"]).exists()
    return rows


def find_project(pid: str) -> dict | None:
    for r in list_projects():
        if r["pid"] == pid:
            return r
    return None


def touch_project(pid: str) -> None:
    conn = _registry()
    try:
        conn.execute("UPDATE projects SET last_opened_at=? WHERE pid=?",
                     (now_iso(), str(pid)))
        conn.commit()
    finally:
        conn.close()


def project_root_for_store(store) -> Path | None:
    """从项目库路径反推项目根；非项目库返回 None。"""
    try:
        p = Path(store.path).resolve()
    except Exception:  # noqa: BLE001
        return None
    if p.parent.name != config.DIR_NAME:
        return None
    root = p.parent.parent
    if (root / config.DIR_NAME / config.SCOPE_FILE).is_file():
        return root
    return None


def promote(store, key: str, to: str, *, source_project_id: str | None = None,
            copy_evidence: bool = True) -> dict:
    """单机共享：把节点从项目库显式提升到 shared/profile，并带来源/证据。

    这是复制而不是移动；项目库原记录保留。跨库物理隔离不变。
    """
    to = str(to or "").strip()
    if to not in ("shared", "profile"):
        raise ValueError("共享目标只能是 shared 或 profile，收到 %r" % to)
    n = store.node_get(key)
    if n is None:
        raise KeyError("节点不存在：%s" % key)
    root = project_root_for_store(store)
    sj = read_scope_json(root) if root else {}
    dom = str(source_project_id or (sj.get("id") if isinstance(sj, dict) else "") or "project")
    origin = "project:%s:%s" % (dom, key)
    target = config.home_dir() / ("%s.db" % to)
    ts = Store(target)
    source_ids: set[int] = set()
    evidence_created = evidence_existing = 0
    try:
        if ts.meta_get("scope_kind") is None:
            ts.meta_set("scope_kind", to)
        ts.node_put(
            n["key"], n["claim"], kind=n["kind"], title=n["title"], body=n["body"],
            trigger=n["trigger"], tags=n["tags"], entities=n["entities"],
            stage="active", as_of=n["as_of"], falsified_by=n["falsified_by"],
            verdict=n["verdict"], confidence=n.get("confidence"), scope=to, origin=origin,
        )
        if copy_evidence:
            for ev in store.evidence_list(node_key=key, limit=100000):
                src = store.source_get(ev["source_id"])
                if src is None:
                    continue
                sid, _created = ts.source_add(
                    title=src["title"], kind=src["kind"], publisher=src["publisher"],
                    url=src["url"], published_at=src.get("published_at"),
                    grade=src["grade"], tags=src["tags"], content=src["content"])
                source_ids.add(sid)
                _, ecreated = ts.evidence_add(
                    n["key"], sid, stance=ev["stance"], quote=ev["quote"],
                    locator=ev.get("locator"), weight=ev.get("weight"),
                    note=ev.get("note"))
                if ecreated:
                    evidence_created += 1
                else:
                    evidence_existing += 1
        try:
            from . import graph
            graph.refresh(ts)
        except Exception:  # noqa: BLE001
            pass
    finally:
        ts.close()
    return {
        "key": key, "to": to, "target": str(target), "origin": origin,
        "sources": len(source_ids),
        "evidence": evidence_created + evidence_existing,
        "evidence_created": evidence_created, "evidence_existing": evidence_existing,
    }


def default_weights() -> dict:
    return dict(WEIGHTS)


def default_k() -> dict:
    return dict(K)


def allowed_scope(kind):
    """某个域的库读的时候只收哪些 scope 的节点（QM-53：防跨 scope 混读）。

    - project 库 → 只收 project / default（老数据 default 视同 project）
    - shared / profile → 只收同名 scope
    - harness → None（独立 harness 库，都是它自己的）
    """
    k = str(kind).split(":")[0]
    if k == "project":
        return ("project", "default")
    if k == "harness":
        return None
    return (k,)


def rrf_merge(scoped_rows, weights=None, k=None):
    """加权 RRF 合并：score = w_kind / (60 + rank)（QM-42 写死的这一版）。

    scoped_rows: [(kind, [row, ...]), ...] —— 每个域 recall 的结果（已按域内顺序排好）。
    返回 [(rrf_score, kind, row), ...]，按分高→低；gate 与 `search --scopes` 共用（QM-56）。
    """
    w = dict(WEIGHTS)
    w.update(weights or {})
    out = []
    for kind, rows in (scoped_rows or []):
        base = str(kind).split(":")[0]
        ww = float(w.get(base, 0.5))
        for i, r in enumerate(rows or [], 1):
            out.append((ww / (60.0 + i), kind, r))
    out.sort(key=lambda x: (-x[0], str(x[2].get("key", ""))))
    return out if k is None else out[:int(k)]
