# -*- coding: utf-8 -*-
"""qMemory 公开 SDK（0.11）：本机单机、DB 直读，不依赖 Markdown。

用法：
    from qmemory import QMemory

    mem = QMemory()                    # 当前项目
    mem.add("毛利率将回升", as_of="2026-12-20", falsified_by="连续两季下滑")
    mem.search("毛利率", k=5)
    mem.get("thesis.gm")
    mem.source_add(title="2025 年报", kind="filing", grade="A", url="...")
    mem.evidence_add("thesis.gm", 1, quote="...", locator="p.12")
    mem.promote("thesis.gm", to="shared")
    mem.export_bundle("qmemory.bundle.json")

默认只读当前项目库；要跨项目/共享域检索，显式传 scopes。
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Iterable

from . import (archive, bundle, config, feedback, impact, recall, review, revise,
               score, scopes as scopes_mod)
from .store import Store


class QMemory:
    """一个本机 qMemory 库的公开句柄（默认项目域）。

    ``path`` 显式指定 DB；``cwd`` 用于按项目根路由。默认只读当前库，跨域检索必须
    显式传 ``scopes``，避免把一个项目的记忆静默泄露给另一个项目。
    """

    def __init__(self, path: str | os.PathLike[str] | None = None, *,
                 cwd: str | os.PathLike[str] | None = None,
                 readonly: bool = False):
        self.cwd = str(Path(cwd or os.getcwd()).expanduser().resolve())
        self.path = str(config.resolve_db(str(path) if path is not None else None, cwd=self.cwd))
        self.readonly = bool(readonly)
        self.store = Store(self.path, readonly=self.readonly)
        root = scopes_mod.project_root_for_store(self.store)
        self.project_root = str(root) if root is not None else None
        self.scope_kind = str(self.store.meta_get("scope_kind") or "project")
        if self.scope_kind == "default":
            self.scope_kind = "project"
        sj = scopes_mod.read_scope_json(root) if root is not None else {}
        self.project_id = str(
            (sj.get("id") if isinstance(sj, dict) else None) or
            (Path(self.project_root).name if self.project_root else "project"))

    # ── 生命周期 ───────────────────────────────────────────
    def close(self) -> None:
        try:
            self.store.close()
        except Exception:  # noqa: BLE001
            pass

    def __enter__(self) -> "QMemory":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def __repr__(self) -> str:
        return "QMemory(path=%r, scope=%r)" % (self.path, self.scope_kind)

    @staticmethod
    def projects() -> list[dict]:
        """本机注册表里的项目（路径 / 域 id / 库路径）。"""
        return scopes_mod.list_projects()

    @staticmethod
    def register_project(root=None, **kwargs) -> dict:
        """注册本机项目目录（不移动、不复制任何记忆）。"""
        return scopes_mod.register_project(root, **kwargs)

    # ── 检索与详情 ─────────────────────────────────────────
    def search(self, query: str, k: int = 6, *, scopes: Iterable[str] | str | None = None,
               include_inactive: bool = False, record_shown: bool = False,
               embedder=None) -> list[dict]:
        """检索。默认只查当前库；传 scopes 才跨域（如 ("project","shared","profile")）。"""
        if not scopes:
            return recall.recall(
                self.store, query, k=k, include_inactive=include_inactive,
                record_shown=record_shown, embedder=embedder)
        if isinstance(scopes, str):
            spec = scopes
        else:
            spec = ",".join(str(x) for x in scopes)
        resolved = scopes_mod.resolve(
            self.project_root or self.cwd, scopes=spec, harness=config.harness_id())
        if not resolved:
            return []
        parts: list[tuple[str, list[dict]]] = []
        opened: list[Store] = []
        try:
            for item in resolved:
                if Path(item["path"]).resolve() == Path(self.path).resolve():
                    st = self.store
                else:
                    st = Store(item["path"], readonly=not record_shown)
                    opened.append(st)
                rows = recall.recall(
                    st, query, k=k, include_inactive=include_inactive,
                    record_shown=record_shown, scope=scopes_mod.allowed_scope(item["kind"]),
                    embedder=embedder)
                parts.append((item["kind"], rows))
        finally:
            for st in opened:
                st.close()
        return [row for _score, _kind, row in scopes_mod.rrf_merge(parts, k=k)]

    def get(self, key: str) -> dict | None:
        """节点全貌：node / edges / asserts / reviews / impacts / evidence / sources。"""
        n = self.store.node_get(key)
        if n is None:
            return None
        imps = [x for x in impact.list_impacts(self.store, open_only=False)
                if x.get("source_key") == key or x.get("target_key") == key]
        evs = self.store.evidence_list(node_key=key, limit=100000)
        src: dict[int, dict] = {}
        for e in evs:
            s = self.store.source_get(e["source_id"])
            if s is not None:
                src[int(s["id"])] = s
        return {
            "node": n,
            "edges": self.store.edge_list(key=key),
            "asserts": self.store.assert_list(key=key),
            "reviews": review.review_list(self.store, key=key),
            "impacts": imps,
            "evidence": evs,
            "sources": list(src.values()),
        }

    # ── 写入与判断台账 ─────────────────────────────────────
    def add(self, claim: str, *, key: str | None = None,
            trigger: str | None = None, as_of: str | None = None,
            falsified_by: str | None = None, title: str | None = None,
            body: str | None = None, kind: str | None = None,
            tags=(), entities=(), scope: str | None = None,
            allow_missing: bool = False, confidence: float | None = None) -> dict:
        return revise.remember(
            self.store, claim, key=key, kind=kind or "judgment", title=title, body=body,
            trigger=trigger, tags=tags, entities=entities, as_of=as_of,
            falsified_by=falsified_by, scope=scope or self.scope_kind,
            allow_missing=allow_missing, confidence=confidence)

    def revise(self, key: str, note: str = "", new_claim: str | None = None, *,
               new_key: str | None = None, new_title: str | None = None,
               as_of: str | None = None, falsified_by: str | None = None,
               new_proposition: bool = False, confidence: float | None = None) -> dict:
        return revise.revise(
            self.store, key, note=note, new_claim=new_claim, new_key=new_key,
            new_title=new_title, as_of=as_of, falsified_by=falsified_by,
            new_proposition=new_proposition, confidence=confidence)

    def review(self, key: str, decision: str, *, evidence: str = "",
               assert_id: int | None = None, due_after: str | None = None,
               note: str = "", actor: str = "user", requested_by: str = "user",
               request_id: str | None = None, confidence_after: float | None = None,
               max_impact_depth: int | None = None) -> dict:
        return review.apply_review(
            self.store, key, decision, evidence=evidence, assert_id=assert_id,
            due_after=due_after, note=note, actor=actor, requested_by=requested_by,
            request_id=request_id, confidence_after=confidence_after,
            max_impact_depth=max_impact_depth)

    def use(self, key: str, outcome: str = "accepted", *, right=None,
            purpose: str = "") -> dict:
        return feedback.use(self.store, key, outcome, right=right, purpose=purpose)

    def review_queue(self, today=None, ttl_days: int = 90) -> dict:
        return review.review_queue(self.store, today=today, ttl_days=ttl_days)

    def assert_add(self, text: str, due: str, *, key: str | None = None,
                   group: str = "default") -> int:
        return self.store.assert_add(text, due, key=key, group=group)

    def asserts(self, *, key: str | None = None, status: str | None = None) -> list[dict]:
        return self.store.assert_list(key=key, status=status)

    def metrics(self, today=None) -> dict:
        return score.report(self.store, today=today)

    # ── 来源与证据 ─────────────────────────────────────────
    def source_add(self, *, title: str, **fields):
        return self.store.source_add(title=title, **fields)

    def evidence_add(self, node_key: str, source_id: int, **fields):
        return self.store.evidence_add(node_key, source_id, **fields)

    def sources(self, *, kind: str | None = None, grade: str | None = None,
                limit: int = 500) -> list[dict]:
        return self.store.source_list(kind=kind, grade=grade, limit=limit)

    def evidence(self, *, node_key: str | None = None, source_id: int | None = None,
                 stance: str | None = None, limit: int = 500) -> list[dict]:
        return self.store.evidence_list(
            node_key=node_key, source_id=source_id, stance=stance, limit=limit)

    # ── 项目内/跨项目共享 ───────────────────────────────────
    def promote(self, key: str, to: str = "shared") -> dict:
        return scopes_mod.promote(
            self.store, key, to, source_project_id=self.project_id)

    # ── 归档、迁移与备份 ───────────────────────────────────
    def archive(self, key: str, reason: str = "") -> dict:
        return archive.archive(self.store, key, reason=reason)

    def restore(self, key: str) -> dict:
        return archive.restore(self.store, key)

    def delete(self, key: str, reason: str = "") -> dict:
        return archive.soft_delete(self.store, key, reason=reason)

    def export_bundle(self, out_path: str | os.PathLike[str]) -> dict:
        return bundle.export_bundle(self.store, out_path)

    def import_bundle(self, in_path: str | os.PathLike[str], *,
                      merge: bool = False) -> dict:
        return bundle.import_bundle(self.store, in_path, merge=merge)

    def counts(self) -> dict:
        return self.store.counts()

    def raw(self) -> dict[str, Any]:
        """逃生阀：返回底层 Store 的通用信息（高级用户使用）。"""
        return {"path": self.path, "scope_kind": self.scope_kind,
                "project_id": self.project_id, "schema": self.store.schema_version()}
