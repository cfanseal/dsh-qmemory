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
import json
import urllib.error
import urllib.parse
import urllib.request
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

    def outcome_add(self, node_key: str, **fields):
        return self.store.outcome_add(node_key, **fields)

    def outcomes(self, *, node_key: str | None = None, horizon: str | None = None,
                 limit: int = 500) -> list[dict]:
        return self.store.outcome_list(node_key=node_key, horizon=horizon, limit=limit)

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


class QMemoryClientError(RuntimeError):
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


class QMemoryClient:
    """本地 `qmemory serve` 的 HTTP SDK（只连本机，写请求自动带 token）。

    典型用途：外部脚本/UI 通过本地 HTTP API 读写，不必直接 import core。
    token 缺省从 QMEMORY_ADMIN_TOKEN 或 ~/.qmemory/admin_token 读取。
    """

    def __init__(self, base_url: str = "http://127.0.0.1:8765", *,
                 token: str | None = None, timeout: float = 20.0):
        self.base_url = str(base_url).rstrip("/")
        self.token = (token or os.environ.get("QMEMORY_ADMIN_TOKEN") or
                      self._read_token()).strip()
        self.timeout = float(timeout)

    @staticmethod
    def _read_token() -> str:
        try:
            return (config.home_dir() / "admin_token").read_text(encoding="utf-8").strip()
        except OSError:
            return ""

    def _request(self, method: str, path: str, *, params: dict | None = None,
                 body: dict | None = None, project: str | None = None,
                 domain: str | None = None):
        q = dict(params or {})
        if method == "GET":
            if project:
                q["project"] = project
            if domain:
                q["domain"] = domain
        q = {k: v for k, v in q.items() if v is not None and v != ""}
        data = None
        headers = {"Accept": "application/json"}
        if body is not None:
            b = dict(body)
            if project:
                b["project"] = project
            if domain:
                b["domain"] = domain
            data = json.dumps(b, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
            if self.token:
                headers["X-QMemory-Token"] = self.token
        url = self.base_url + path
        if q:
            url += "?" + urllib.parse.urlencode(q)
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                raw = r.read().decode("utf-8")
                return json.loads(raw) if raw else None
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", "replace")
            try:
                msg = json.loads(raw).get("error") or raw
            except ValueError:
                msg = raw
            raise QMemoryClientError(str(msg), status=e.code)

    def overview(self, *, project=None, domain=None):
        return self._request("GET", "/api/overview", project=project, domain=domain)

    def spaces(self):
        return self._request("GET", "/api/spaces")

    def search(self, query: str, k: int = 6, *, project=None, domain=None):
        return self._request("GET", "/api/search", params={"q": query, "k": int(k)},
                             project=project, domain=domain)

    def get(self, key: str, *, project=None, domain=None):
        return self._request("GET", "/api/node", params={"key": key},
                             project=project, domain=domain)

    def nodes(self, *, q: str | None = None, kind: str | None = None,
              stage: str | None = None, scope: str | None = None, limit: int = 500,
              project=None, domain=None):
        return self._request("GET", "/api/nodes", params={
            "q": q, "kind": kind, "stage": stage, "scope": scope, "limit": int(limit),
        }, project=project, domain=domain)

    def review_queue(self, *, project=None, domain=None):
        return self._request("GET", "/api/review-queue", project=project, domain=domain)

    def metrics(self, *, project=None, domain=None):
        return self._request("GET", "/api/metrics", project=project, domain=domain)

    def outcomes(self, *, node: str | None = None, horizon: str | None = None,
                 limit: int = 500, project=None, domain=None):
        return self._request("GET", "/api/outcomes", params={
            "node": node, "horizon": horizon, "limit": int(limit),
        }, project=project, domain=domain)

    def add(self, claim: str, *, key=None, as_of=None, falsified_by=None,
            trigger=None, tags="", title=None, body=None, project=None, domain=None):
        return self._request("POST", "/api/add", body={
            "claim": claim, "key": key, "as_of": as_of, "falsified_by": falsified_by,
            "trigger": trigger, "tags": tags, "title": title, "body": body,
        }, project=project, domain=domain)

    def review(self, key: str, decision: str, *, evidence: str = "",
               note: str = "", assert_id: int | None = None,
               project=None, domain=None):
        return self._request("POST", "/api/review", body={
            "key": key, "decision": decision, "evidence": evidence, "note": note,
            "assert_id": assert_id,
        }, project=project, domain=domain)

    def outcome_add(self, node_key: str, *, outcome: str, horizon: str = "1Y",
                    evaluated_at=None, return_pct=None, benchmark_return_pct=None,
                    alpha_pct=None, max_drawdown_pct=None, catalyst_hit=None,
                    note: str = "", source_id=None, project=None, domain=None):
        return self._request("POST", "/api/outcome/add", body={
            "node": node_key, "outcome": outcome, "horizon": horizon,
            "evaluated_at": evaluated_at, "return_pct": return_pct,
            "benchmark_return_pct": benchmark_return_pct, "alpha_pct": alpha_pct,
            "max_drawdown_pct": max_drawdown_pct, "catalyst_hit": catalyst_hit,
            "note": note, "source_id": source_id,
        }, project=project, domain=domain)

    def promote(self, key: str, to: str = "shared", *, project=None, domain=None):
        return self._request("POST", "/api/promote", body={"key": key, "to": to},
                             project=project, domain=domain)

    def source_add(self, *, title: str, project=None, domain=None, **fields):
        return self._request("POST", "/api/source/add",
                             body={"title": title, **fields},
                             project=project, domain=domain)

    def evidence_add(self, node_key: str, source_id: int, *, project=None,
                     domain=None, **fields):
        return self._request("POST", "/api/evidence/add",
                             body={"node": node_key, "source": source_id, **fields},
                             project=project, domain=domain)
