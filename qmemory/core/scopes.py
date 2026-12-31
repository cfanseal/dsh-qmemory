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
from pathlib import Path

from . import config
from .store import Store

WEIGHTS = {"project": 1.0, "harness": 0.9, "shared": 0.6, "profile": 0.4}
K = {"project": 3, "harness": 2, "shared": 2, "profile": 1}
TAGS = {"project": "项", "harness": "宿", "shared": "摊", "profile": "我"}
ALL_KINDS = ("project", "harness", "shared", "profile")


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
