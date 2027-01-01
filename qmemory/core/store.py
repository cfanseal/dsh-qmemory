# -*- coding: utf-8 -*-
"""SQLite 存储层 —— 知识库唯一真源。

表：nodes（知识）· edges（边）· uses（采用明细）· asserts（断言）·
    candidates（涌现候选）· findings（审计发现）· reviews（复核）·
    impacts（影响）· sources（来源）· evidence（证据）· outcomes（结果）· meta（元信息）；
    schema v6 增加结果/复盘层（v5 为来源/证据层）。
memory/ 目录只是 export 出来的观察视图，可随时重建。
"""
from __future__ import annotations

import json
import shutil
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

from . import config
from .util import now_iso, sha1_short, to_date

SCHEMA_VERSION = "6"   # 0.12：outcomes；v5 含 sources/evidence，v4 archive，v3 review/impact


class SchemaUpgradeRequired(RuntimeError):
    """只读打开旧 schema 时的明确错误：先跑一次可写命令完成迁移。"""

KINDS = ("judgment", "fact", "entity", "opinion", "question")
STAGES = ("active", "settled", "superseded", "retired")
VERDICTS = ("pending", "supported", "falsified")
USE_OUTCOMES = ("accepted", "rejected")
ASSERT_STATUS = ("pending", "true", "false", "void")
CAND_STATUS = ("open", "accepted", "dismissed")
FINDING_STATUS = ("open", "fixed", "waived")
FINDING_LEVELS = ("info", "warn", "error")
SOURCE_KINDS = ("filing", "news", "report", "book", "paper", "note", "dataset", "other")
SOURCE_GRADES = ("A", "B", "C", "D")   # A 公告/原始数据 > B 研报/权威 > C 媒体 > D 传闻
EVIDENCE_STANCES = ("supports", "contradicts", "context")
OUTCOME_VALUES = ("hit", "miss", "partial", "neutral")

DDL = (
    """CREATE TABLE IF NOT EXISTS nodes(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        key TEXT NOT NULL UNIQUE,
        kind TEXT NOT NULL DEFAULT 'judgment',
        scope TEXT NOT NULL DEFAULT 'default',
        title TEXT,
        claim TEXT NOT NULL,
        body TEXT,
        trigger TEXT,
        tags TEXT NOT NULL DEFAULT '',
        entities TEXT NOT NULL DEFAULT '',
        stage TEXT NOT NULL DEFAULT 'active',
        as_of TEXT,
        falsified_by TEXT,
        verdict TEXT NOT NULL DEFAULT 'pending',
        confidence REAL NOT NULL DEFAULT 0.5,
        hits INTEGER NOT NULL DEFAULT 0,
        shown INTEGER NOT NULL DEFAULT 0,
        rejected INTEGER NOT NULL DEFAULT 0,
        last_used TEXT,
        revise_count INTEGER NOT NULL DEFAULT 0,
        supersedes TEXT,
        superseded_by TEXT,
        origin TEXT,
        escape_flag INTEGER NOT NULL DEFAULT 0,
        archived_at TEXT,
        archive_reason TEXT,
        brightness REAL NOT NULL DEFAULT 0,
        stars INTEGER NOT NULL DEFAULT 1,
        degree INTEGER NOT NULL DEFAULT 0,
        created_at TEXT,
        updated_at TEXT
    )""",
    "CREATE INDEX IF NOT EXISTS idx_nodes_kind ON nodes(kind)",
    "CREATE INDEX IF NOT EXISTS idx_nodes_stage ON nodes(stage)",
    "CREATE INDEX IF NOT EXISTS idx_nodes_scope ON nodes(scope)",
    """CREATE TABLE IF NOT EXISTS edges(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        a TEXT NOT NULL,
        b TEXT NOT NULL,
        rel TEXT NOT NULL,
        kind4 TEXT NOT NULL DEFAULT 'semantic',
        direction TEXT NOT NULL DEFAULT 'legacy',
        strength REAL NOT NULL DEFAULT 3.0,
        weight REAL NOT NULL DEFAULT 0,
        cross_validate INTEGER NOT NULL DEFAULT 1,
        evidence TEXT NOT NULL DEFAULT '',
        created_at TEXT,
        updated_at TEXT,
        UNIQUE(a, b, rel)
    )""",
    "CREATE INDEX IF NOT EXISTS idx_edges_a ON edges(a)",
    "CREATE INDEX IF NOT EXISTS idx_edges_b ON edges(b)",
    "CREATE INDEX IF NOT EXISTS idx_edges_kind4 ON edges(kind4)",
    """CREATE TABLE IF NOT EXISTS uses(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        key TEXT NOT NULL,
        used_at TEXT NOT NULL,
        purpose TEXT NOT NULL DEFAULT '',
        outcome TEXT NOT NULL DEFAULT 'accepted',
        right INTEGER,
        judged_at TEXT
    )""",
    "CREATE INDEX IF NOT EXISTS idx_uses_key ON uses(key)",
    """CREATE TABLE IF NOT EXISTS asserts(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        group_name TEXT NOT NULL DEFAULT 'default',
        text TEXT NOT NULL,
        key TEXT,
        migrated_from TEXT,
        due TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending',
        note TEXT NOT NULL DEFAULT '',
        judged_at TEXT,
        created_at TEXT
    )""",
    "CREATE INDEX IF NOT EXISTS idx_asserts_status ON asserts(status)",
    """CREATE TABLE IF NOT EXISTS candidates(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fp TEXT NOT NULL UNIQUE,
        kind TEXT NOT NULL,
        payload TEXT NOT NULL,
        score REAL NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'open',
        created_at TEXT,
        resolved_at TEXT
    )""",
    "CREATE INDEX IF NOT EXISTS idx_candidates_status ON candidates(status)",
    """CREATE TABLE IF NOT EXISTS findings(
        fid TEXT PRIMARY KEY,
        rule TEXT NOT NULL,
        level TEXT NOT NULL DEFAULT 'warn',
        detail TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'open',
        created_at TEXT,
        updated_at TEXT
    )""",
    "CREATE INDEX IF NOT EXISTS idx_findings_status ON findings(status)",
    """CREATE TABLE IF NOT EXISTS reviews(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        key TEXT NOT NULL,
        assert_id INTEGER,
        decision TEXT NOT NULL,
        evidence TEXT NOT NULL DEFAULT '',
        note TEXT NOT NULL DEFAULT '',
        actor TEXT NOT NULL DEFAULT 'user',
        requested_by TEXT NOT NULL DEFAULT 'user',
        previous_verdict TEXT,
        next_verdict TEXT,
        due_after TEXT,
        confidence_after REAL,
        request_id TEXT UNIQUE,
        created_at TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS idx_reviews_key ON reviews(key)",
    "CREATE INDEX IF NOT EXISTS idx_reviews_assert ON reviews(assert_id)",
    "CREATE INDEX IF NOT EXISTS idx_reviews_created ON reviews(created_at)",
    """CREATE TABLE IF NOT EXISTS impacts(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        source_key TEXT NOT NULL,
        target_key TEXT NOT NULL,
        reason TEXT NOT NULL,
        source_ref TEXT NOT NULL,
        depth INTEGER NOT NULL DEFAULT 1,
        path TEXT NOT NULL DEFAULT '[]',
        status TEXT NOT NULL DEFAULT 'open',
        created_at TEXT NOT NULL,
        resolved_at TEXT,
        resolved_by TEXT,
        fp TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS idx_impacts_target ON impacts(target_key, status)",
    "CREATE INDEX IF NOT EXISTS idx_impacts_source ON impacts(source_key, status)",
    "CREATE UNIQUE INDEX IF NOT EXISTS idx_impacts_open ON impacts(fp) WHERE status='open'",
    """CREATE TABLE IF NOT EXISTS sources(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fp TEXT NOT NULL UNIQUE,
        kind TEXT NOT NULL DEFAULT 'note',
        title TEXT NOT NULL,
        publisher TEXT NOT NULL DEFAULT '',
        url TEXT NOT NULL DEFAULT '',
        published_at TEXT,
        ingested_at TEXT NOT NULL,
        grade TEXT NOT NULL DEFAULT 'C',
        tags TEXT NOT NULL DEFAULT '',
        content TEXT NOT NULL DEFAULT '',
        created_at TEXT,
        updated_at TEXT
    )""",
    "CREATE INDEX IF NOT EXISTS idx_sources_kind ON sources(kind)",
    "CREATE INDEX IF NOT EXISTS idx_sources_published ON sources(published_at)",
    """CREATE TABLE IF NOT EXISTS evidence(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fp TEXT NOT NULL UNIQUE,
        node_key TEXT NOT NULL,
        source_id INTEGER NOT NULL,
        stance TEXT NOT NULL DEFAULT 'supports',
        quote TEXT NOT NULL DEFAULT '',
        locator TEXT NOT NULL DEFAULT '',
        weight REAL NOT NULL DEFAULT 1.0,
        note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS idx_evidence_node ON evidence(node_key)",
    "CREATE INDEX IF NOT EXISTS idx_evidence_source ON evidence(source_id)",
    "CREATE INDEX IF NOT EXISTS idx_evidence_stance ON evidence(stance)",
    """CREATE TABLE IF NOT EXISTS outcomes(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fp TEXT NOT NULL UNIQUE,
        node_key TEXT NOT NULL,
        horizon TEXT NOT NULL DEFAULT '1Y',
        evaluated_at TEXT NOT NULL,
        outcome TEXT NOT NULL,
        return_pct REAL,
        benchmark_return_pct REAL,
        alpha_pct REAL,
        max_drawdown_pct REAL,
        catalyst_hit INTEGER,
        note TEXT NOT NULL DEFAULT '',
        source_id INTEGER,
        created_at TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS idx_outcomes_node ON outcomes(node_key, horizon)",
    "CREATE INDEX IF NOT EXISTS idx_outcomes_eval ON outcomes(evaluated_at)",
    """CREATE TABLE IF NOT EXISTS meta(
        key TEXT PRIMARY KEY,
        value TEXT
    )""",
)

_NODE_UPDATABLE = {
    "kind", "scope", "title", "claim", "body", "trigger", "tags", "entities",
    "stage", "as_of", "falsified_by", "verdict", "hits", "shown", "rejected",
    "last_used", "revise_count", "supersedes", "superseded_by", "origin", "escape_flag",
    "archived_at", "archive_reason", "confidence",
    "brightness", "stars", "degree", "created_at", "updated_at",
}


def _row(r) -> dict | None:
    return dict(r) if r is not None else None


def _rows(rs: Iterable) -> list[dict]:
    return [dict(r) for r in rs]


class Store:
    """一个项目一份 SQLite。用法：with Store(path) as st: ...

    readonly=True：用 `file:...?mode=ro` 只读连接，跳过 _init_schema / WAL PRAGMA（QM-43）。
    """

    def __init__(self, path: str | Any = ":memory:", *, readonly: bool = False):
        self.readonly = bool(readonly)
        self.path = str(path) if str(path) == ":memory:" else config.prepare(path)
        self._tx_depth = 0
        if self.readonly and self.path != ":memory:":
            uri = "file:%s?mode=ro" % Path(self.path).as_posix()
            self.conn = sqlite3.connect(uri, uri=True)
            self.conn.row_factory = sqlite3.Row
            try:
                self._check_readonly_schema()
            except Exception:
                self.conn.close()
                raise
            return
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        try:
            self.conn.execute("PRAGMA busy_timeout=5000")
        except sqlite3.Error:
            pass
        try:
            self.conn.execute("PRAGMA journal_mode=WAL")
        except sqlite3.Error:
            pass
        self._init_schema()

    # ── 基础 ────────────────────────────────────────────────
    def _existing_schema_version(self) -> str | None:
        try:
            row = self.conn.execute(
                "SELECT value FROM meta WHERE key='schema_version'").fetchone()
            return str(row[0]) if row else None
        except sqlite3.Error:
            return None

    def _check_readonly_schema(self) -> None:
        ver = self._existing_schema_version()
        if ver != SCHEMA_VERSION:
            raise SchemaUpgradeRequired(
                "qMemory 数据库 schema=%s，当前代码需要 v%s；只读连接不能自动迁移。"
                "请先执行一次可写命令（如 qmemory init 或 qmemory add）"
                "并确认备份后再读。db=%s" % (ver or "missing", SCHEMA_VERSION, self.path)
            )

    def _backup_before_migration(self, old_ver: str) -> Path:
        p = Path(self.path)
        dst_dir = p.parent / "backups"
        dst_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        dst = dst_dir / ("%s-v%s-%s%s" % (p.stem, old_ver, stamp, p.suffix or ".db"))
        if dst.exists():
            dst = dst_dir / ("%s-v%s-%s-%s%s" % (p.stem, old_ver, stamp, "x", p.suffix or ".db"))
        try:
            self.conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        except sqlite3.Error:
            pass
        shutil.copy2(p, dst)
        return dst

    def _init_schema(self) -> None:
        old_ver = self._existing_schema_version()
        if old_ver and old_ver != SCHEMA_VERSION and self.path != ":memory:":
            self._backup_before_migration(old_ver)
        with self.conn:
            for stmt in DDL:
                self.conn.execute(stmt)
            # v1/v2 → v3 迁移：只加列/建表，不改旧行（幂等）。
            cols = {r[1] for r in self.conn.execute("PRAGMA table_info(nodes)").fetchall()}
            if "origin" not in cols:
                self.conn.execute("ALTER TABLE nodes ADD COLUMN origin TEXT")
            if "confidence" not in cols:
                self.conn.execute("ALTER TABLE nodes ADD COLUMN confidence REAL NOT NULL DEFAULT 0.5")
            if "archived_at" not in cols:
                self.conn.execute("ALTER TABLE nodes ADD COLUMN archived_at TEXT")
            if "archive_reason" not in cols:
                self.conn.execute("ALTER TABLE nodes ADD COLUMN archive_reason TEXT")
            ecols = {r[1] for r in self.conn.execute("PRAGMA table_info(edges)").fetchall()}
            if "direction" not in ecols:
                self.conn.execute("ALTER TABLE edges ADD COLUMN direction TEXT NOT NULL DEFAULT 'legacy'")
            acols = {r[1] for r in self.conn.execute("PRAGMA table_info(asserts)").fetchall()}
            if "migrated_from" not in acols:
                self.conn.execute("ALTER TABLE asserts ADD COLUMN migrated_from TEXT")
            self.conn.execute(
                "INSERT OR IGNORE INTO meta(key, value) VALUES('schema_version', ?)",
                (SCHEMA_VERSION,),
            )
            row = self.conn.execute(
                "SELECT value FROM meta WHERE key='schema_version'").fetchone()
            if row and str(row[0]) != str(SCHEMA_VERSION):
                self.conn.execute(
                    "UPDATE meta SET value=? WHERE key='schema_version'", (SCHEMA_VERSION,))
            self.conn.execute(
                "INSERT OR IGNORE INTO meta(key, value) VALUES('created_at', ?)",
                (now_iso(),),
            )

    @contextmanager
    def transaction(self):
        """One atomic write transaction (BEGIN IMMEDIATE)."""
        if self._tx_depth:
            # 内层不另开事务；由最外层统一 commit/rollback。
            self._tx_depth += 1
            try:
                yield self.conn
            finally:
                self._tx_depth -= 1
            return
        self.conn.execute("BEGIN IMMEDIATE")
        self._tx_depth += 1
        try:
            yield self.conn
        except BaseException:
            self.conn.rollback()
            raise
        else:
            self.conn.commit()
        finally:
            self._tx_depth -= 1

    def close(self) -> None:
        try:
            self.conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        except sqlite3.Error:
            pass
        try:
            self.conn.close()
        except sqlite3.Error:
            pass

    def __enter__(self) -> "Store":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    # ── meta ───────────────────────────────────────────────
    def meta_get(self, key: str, default=None):
        r = self.conn.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
        return r["value"] if r else default

    def meta_set(self, key: str, value) -> None:
        with self.conn:
            self.conn.execute(
                "INSERT INTO meta(key, value) VALUES(?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, str(value)),
            )

    # ── nodes ──────────────────────────────────────────────
    def node_get(self, key: str) -> dict | None:
        return _row(self.conn.execute("SELECT * FROM nodes WHERE key=?", (str(key),)).fetchone())

    def node_put(
        self,
        key: str,
        claim: str,
        *,
        kind: str | None = None,
        title: str | None = None,
        body: str | None = None,
        trigger: str | None = None,
        tags: str | list | tuple | None = None,
        entities: str | list | tuple | None = None,
        stage: str | None = None,
        as_of: str | None = None,
        falsified_by: str | None = None,
        verdict: str | None = None,
        scope: str | None = None,
        supersedes: str | None = None,
        origin: str | None = None,
        escape: bool | None = None,
        confidence: float | None = None,
        archived_at: str | None = None,
        archive_reason: str | None = None,
    ) -> dict:
        """写入一条知识。已存在时：只覆盖显式传入（非 None）的字段。"""
        key = str(key).strip()
        if not key:
            raise ValueError("key 不能为空")
        claim = str(claim).strip()
        if not claim:
            raise ValueError("claim 不能为空")
        if stage is not None and stage not in STAGES:
            raise ValueError("stage 必须是 %s，收到 %r" % (STAGES, stage))
        if verdict is not None and verdict not in VERDICTS:
            raise ValueError("verdict 必须是 %s，收到 %r" % (VERDICTS, verdict))
        if kind is not None and kind not in KINDS:
            raise ValueError("kind 必须是 %s，收到 %r" % (KINDS, kind))   # QM-14：KINDS 不再是死常量
        if confidence is not None:
            try:
                confidence = float(confidence)
            except (TypeError, ValueError):
                raise ValueError("confidence 必须是 0..1 的数字")
            if not (0.0 <= confidence <= 1.0):
                raise ValueError("confidence 必须在 0..1，收到 %r" % confidence)

        def _tag(v):
            if v is None:
                return None
            return ",".join(x.strip() for x in (v.split(",") if isinstance(v, str) else v) if str(x).strip())

        def _date(v):
            if v is None:
                return None
            d = to_date(v)
            return d.isoformat() if d else str(v)

        now = now_iso()
        old = self.node_get(key)
        if old is None:
            self.conn.execute(
                "INSERT INTO nodes(key, kind, scope, title, claim, body, trigger, tags, entities,"
                " stage, as_of, falsified_by, verdict, confidence, supersedes, origin, escape_flag,"
                " archived_at, archive_reason, created_at, updated_at)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    key,
                    kind or "judgment",
                    scope or "default",
                    title if title is not None else claim[:60],
                    claim,
                    body or "",
                    trigger or "",
                    _tag(tags) or "",
                    _tag(entities) or "",
                    stage or "active",
                    _date(as_of),
                    falsified_by or "",
                    verdict or "pending",
                    0.5 if confidence is None else confidence,
                    supersedes,
                    origin,
                    1 if escape else 0,
                    archived_at,
                    archive_reason,
                    now,
                    now,
                ),
            )
        else:
            sets, args = [], []
            for col, val in (
                ("kind", kind), ("scope", scope), ("title", title), ("claim", claim),
                ("body", body), ("trigger", trigger), ("tags", _tag(tags)),
                ("entities", _tag(entities)), ("stage", stage), ("as_of", _date(as_of)),
                ("falsified_by", falsified_by), ("verdict", verdict), ("supersedes", supersedes),
                ("origin", origin), ("confidence", confidence),
                ("archived_at", archived_at), ("archive_reason", archive_reason),
            ):
                if val is not None:
                    sets.append("%s=?" % col)
                    args.append(val)
            if escape is not None:
                sets.append("escape_flag=MAX(escape_flag, ?)")   # QM-06：留痕只增不减
                args.append(1 if escape else 0)
            sets.append("updated_at=?")
            args.append(now)
            args.append(key)
            self.conn.execute("UPDATE nodes SET %s WHERE key=?" % ", ".join(sets), args)
        self.conn.commit()
        return self.node_get(key)  # type: ignore[return-value]

    def node_update(self, key: str, **fields) -> dict | None:
        """底层字段更新（白名单列）。业务层请优先用各模块的函数。"""
        bad = set(fields) - _NODE_UPDATABLE
        if bad:
            raise KeyError("不可更新的字段：%s" % sorted(bad))
        if not fields:
            return self.node_get(key)
        fields["updated_at"] = fields.get("updated_at", now_iso())
        cols = ", ".join("%s=?" % k for k in fields)
        args = list(fields.values()) + [str(key)]
        self.conn.execute("UPDATE nodes SET %s WHERE key=?" % cols, args)
        self.conn.commit()
        return self.node_get(key)

    def node_list(self, *, kind=None, stage=None, scope=None) -> list[dict]:
        sql = "SELECT * FROM nodes WHERE 1=1"
        args: list[Any] = []
        if kind:
            kinds = (kind,) if isinstance(kind, str) else tuple(kind)
            sql += " AND kind IN (%s)" % ",".join("?" * len(kinds))
            args.extend(kinds)
        if stage:
            stages = (stage,) if isinstance(stage, str) else tuple(stage)
            sql += " AND stage IN (%s)" % ",".join("?" * len(stages))
            args.extend(stages)
        if scope:
            scopes = (scope,) if isinstance(scope, str) else tuple(scope)
            sql += " AND scope IN (%s)" % ",".join("?" * len(scopes))
            args.extend(scopes)
        sql += " ORDER BY key"
        return _rows(self.conn.execute(sql, args).fetchall())

    def node_count(self, **kw) -> int:
        return len(self.node_list(**kw))

    # ── edges ──────────────────────────────────────────────
    def edge_add(
        self,
        a: str,
        b: str,
        rel: str = "relates",
        *,
        kind4: str | None = None,
        strength: float = 3.0,
        evidence: str = "",
        cross_validate: int = 1,
        direction: str = "forward",
    ) -> dict:
        """加一条边（同 a,b,rel 幂等 upsert）。weight 按 graph.edge_weight 公式算。"""
        from . import graph

        a, b = str(a).strip(), str(b).strip()
        if a == b:
            raise ValueError("不允许自环边：%s" % a)
        # QM-13：库层也要校验端点（CLI 侧本来就有）
        if self.node_get(a) is None or self.node_get(b) is None:
            raise ValueError("边的端点不存在：%s → %s" % (a, b))
        rel = (rel or "relates").strip()
        k4 = kind4 or graph.infer_kind4(rel)
        if k4 not in graph.KIND4_WEIGHT:
            raise ValueError("kind4 必须是 %s，收到 %r" % (tuple(graph.KIND4_WEIGHT), k4))
        if direction not in ("forward", "legacy"):
            raise ValueError("direction 必须是 forward / legacy，收到 %r" % (direction,))
        w = graph.edge_weight(kind4=k4, rel=rel, strength=strength, cross_validate=cross_validate)
        now = now_iso()
        with self.conn:
            self.conn.execute(
                "INSERT INTO edges(a, b, rel, kind4, direction, strength, weight, cross_validate, evidence, created_at, updated_at)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?)"
                " ON CONFLICT(a, b, rel) DO UPDATE SET kind4=excluded.kind4, strength=excluded.strength,"
                " weight=excluded.weight, cross_validate=excluded.cross_validate, evidence=excluded.evidence,"
                " direction=excluded.direction, updated_at=excluded.updated_at",
                (a, b, rel, k4, direction, float(strength), float(w), int(cross_validate), evidence or "", now, now),
            )
        return self.edge_get(a, b, rel)  # type: ignore[return-value]

    def edge_get(self, a: str, b: str, rel: str | None = None) -> dict | None:
        if rel is None:
            return _row(self.conn.execute(
                "SELECT * FROM edges WHERE (a=? AND b=?) OR (a=? AND b=?)", (a, b, b, a)).fetchone())
        return _row(self.conn.execute(
            "SELECT * FROM edges WHERE a=? AND b=? AND rel=?", (a, b, rel)).fetchone())

    def edge_list(self, *, key=None, kind4=None, rel=None) -> list[dict]:
        sql = "SELECT * FROM edges WHERE 1=1"
        args: list[Any] = []
        if key:
            sql += " AND (a=? OR b=?)"
            args.extend([key, key])
        if kind4:
            sql += " AND kind4=?"
            args.append(kind4)
        if rel:
            sql += " AND rel=?"
            args.append(rel)
        sql += " ORDER BY weight DESC, id"
        return _rows(self.conn.execute(sql, args).fetchall())

    def edge_delete(self, a: str, b: str, rel: str | None = None) -> int:
        if rel is None:
            cur = self.conn.execute("DELETE FROM edges WHERE (a=? AND b=?) OR (a=? AND b=?)", (a, b, b, a))
        else:
            cur = self.conn.execute("DELETE FROM edges WHERE a=? AND b=? AND rel=?", (a, b, rel))
        self.conn.commit()
        return cur.rowcount

    # ── uses（采用明细）────────────────────────────────────
    def use_record(self, key: str, outcome: str = "accepted", *, right=None,
                   purpose: str = "", today: str | None = None) -> dict:
        """记一次「采用」。accepted → hits+1；rejected → 不加 hits，rejected+1。"""
        if outcome not in USE_OUTCOMES:
            raise ValueError("outcome 必须是 %s，收到 %r" % (USE_OUTCOMES, outcome))
        if self.node_get(key) is None:
            raise KeyError("节点不存在：%s" % key)
        now = now_iso()
        right_i = None if right is None else (1 if right else 0)
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO uses(key, used_at, purpose, outcome, right) VALUES (?,?,?,?,?)",
                (key, now, purpose or "", outcome, right_i),
            )
            if outcome == "accepted":
                self.conn.execute(
                    "UPDATE nodes SET hits=hits+1, last_used=?, updated_at=? WHERE key=?",
                    (now, now, key),
                )
            else:
                self.conn.execute(
                    "UPDATE nodes SET rejected=rejected+1, updated_at=? WHERE key=?", (now, key))
        return {"id": cur.lastrowid, "key": key, "outcome": outcome, "right": right_i}

    def use_judge(self, use_id: int, right) -> dict | None:
        """给某次采用判对错：right=True/False。"""
        now = now_iso()
        with self.conn:
            self.conn.execute(
                "UPDATE uses SET right=?, judged_at=? WHERE id=?",
                (1 if right else 0, now, int(use_id)),
            )
        return _row(self.conn.execute("SELECT * FROM uses WHERE id=?", (int(use_id),)).fetchone())

    def use_list(self, *, key=None, outcome=None, limit: int = 200) -> list[dict]:
        sql = "SELECT * FROM uses WHERE 1=1"
        args: list[Any] = []
        if key:
            sql += " AND key=?"
            args.append(key)
        if outcome:
            sql += " AND outcome=?"
            args.append(outcome)
        sql += " ORDER BY id DESC LIMIT ?"
        args.append(int(limit))
        return _rows(self.conn.execute(sql, args).fetchall())

    # ── asserts（断言）──────────────────────────────────────
    def assert_add(self, text: str, due: str, *, key: str | None = None,
                   group: str = "default", today: str | None = None) -> int:
        text = str(text).strip()
        if not text:
            raise ValueError("断言 text 不能为空")
        d = to_date(due)
        if d is None:
            raise ValueError("due 必须是 YYYY-MM-DD，收到 %r" % (due,))
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO asserts(group_name, text, key, due, status, created_at) VALUES (?,?,?,?, 'pending', ?)",
                (group or "default", text, key, d.isoformat(), now_iso()),
            )
        return int(cur.lastrowid or 0)

    def assert_get(self, aid: int) -> dict | None:
        return _row(self.conn.execute("SELECT * FROM asserts WHERE id=?", (int(aid),)).fetchone())

    def assert_list(self, *, status=None, key=None) -> list[dict]:
        sql = "SELECT * FROM asserts WHERE 1=1"
        args: list[Any] = []
        if status:
            sql += " AND status=?"
            args.append(status)
        if key:
            sql += " AND key=?"
            args.append(key)
        sql += " ORDER BY due, id"
        return _rows(self.conn.execute(sql, args).fetchall())

    def assert_judge(self, aid: int, status: str, note: str = "") -> dict:
        if status not in ("true", "false", "void"):
            raise ValueError("status 只能是 true / false / void，收到 %r" % (status,))
        row = self.assert_get(aid)
        if row is None:
            raise KeyError("断言不存在：%s" % aid)
        with self.conn:
            self.conn.execute(
                "UPDATE asserts SET status=?, note=?, judged_at=? WHERE id=?",
                (status, note or "", now_iso(), int(aid)),
            )
        return self.assert_get(aid)  # type: ignore[return-value]

    # ── candidates（涌现候选）────────────────────────────────
    def cand_add(self, kind: str, payload: dict, score: float = 0.0) -> tuple[int, bool]:
        """幂等写入候选；返回 (id, 是否新建)。同指纹已存在（含已处理）→ 不重开。"""
        fp = sha1_short(kind + "|" + json.dumps(payload, ensure_ascii=False, sort_keys=True))
        row = self.conn.execute("SELECT id FROM candidates WHERE fp=?", (fp,)).fetchone()
        if row:
            return int(row["id"]), False
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO candidates(fp, kind, payload, score, status, created_at) VALUES (?,?,?,?, 'open', ?)",
                (fp, kind, json.dumps(payload, ensure_ascii=False), float(score), now_iso()),
            )
        return int(cur.lastrowid or 0), True

    def cand_get(self, cid: int) -> dict | None:
        r = _row(self.conn.execute("SELECT * FROM candidates WHERE id=?", (int(cid),)).fetchone())
        if r:
            r["payload"] = json.loads(r["payload"])
        return r

    def cand_list(self, *, status: str | None = None) -> list[dict]:
        if status:
            rs = self.conn.execute(
                "SELECT * FROM candidates WHERE status=? ORDER BY id", (status,)).fetchall()
        else:
            rs = self.conn.execute("SELECT * FROM candidates ORDER BY id").fetchall()
        out = []
        for r in rs:
            d = dict(r)
            d["payload"] = json.loads(d["payload"])
            out.append(d)
        return out

    def cand_resolve(self, cid: int, status: str) -> dict:
        if status not in ("accepted", "dismissed"):
            raise ValueError("候选只能置 accepted / dismissed，收到 %r" % (status,))
        if self.cand_get(cid) is None:
            raise KeyError("候选不存在：%s" % cid)
        with self.conn:
            self.conn.execute(
                "UPDATE candidates SET status=?, resolved_at=? WHERE id=?",
                (status, now_iso(), int(cid)),
            )
        return self.cand_get(cid)  # type: ignore[return-value]

    # ── findings（审计发现）─────────────────────────────────
    def finding_upsert(self, rule: str, detail: str, level: str = "warn",
                       subject: str | None = None) -> str:
        """subject：稳定主体键（QM-18）。给了就用它算 fid，detail 变了也不换条。"""
        if level not in FINDING_LEVELS:
            raise ValueError("level 必须是 %s" % (FINDING_LEVELS,))
        fid = sha1_short(rule + "|" + (subject if subject is not None else detail))
        now = now_iso()
        old = self.finding_get(fid)
        with self.conn:
            if old is None:
                self.conn.execute(
                    "INSERT INTO findings(fid, rule, level, detail, status, created_at, updated_at)"
                    " VALUES (?,?,?,?, 'open', ?, ?)",
                    (fid, rule, level, detail, now, now),
                )
            else:
                status = "open" if old["status"] == "fixed" else old["status"]
                self.conn.execute(
                    "UPDATE findings SET level=?, detail=?, status=?, updated_at=? WHERE fid=?",
                    (level, detail, status, now, fid),
                )
        return fid

    def finding_get(self, fid: str) -> dict | None:
        return _row(self.conn.execute("SELECT * FROM findings WHERE fid=?", (fid,)).fetchone())

    def finding_list(self, *, status=None, level=None) -> list[dict]:
        sql = "SELECT * FROM findings WHERE 1=1"
        args: list[Any] = []
        if status:
            sql += " AND status=?"
            args.append(status)
        if level:
            sql += " AND level=?"
            args.append(level)
        sql += " ORDER BY CASE level WHEN 'error' THEN 0 WHEN 'warn' THEN 1 ELSE 2 END, fid"
        return _rows(self.conn.execute(sql, args).fetchall())

    def finding_set_status(self, fid: str, status: str) -> dict:
        if status not in FINDING_STATUS:
            raise ValueError("status 必须是 %s" % (FINDING_STATUS,))
        if self.finding_get(fid) is None:
            raise KeyError("finding 不存在：%s" % fid)
        with self.conn:
            self.conn.execute("UPDATE findings SET status=?, updated_at=? WHERE fid=?", (status, now_iso(), fid))
        return self.finding_get(fid)  # type: ignore[return-value]

    # ── sources（来源）──────────────────────────────────────
    def source_add(self, *, title: str, kind: str | None = None,
                   publisher: str | None = None, url: str | None = None,
                   published_at: str | None = None, grade: str | None = None,
                   tags=None, content: str | None = None) -> tuple[int, bool]:
        """幂等写来源；返回 (id, 是否新建)。

        QM-78 自然键：有 URL 用 URL；无 URL 用 title|publisher|published_at。
        同键再次写入时只更新显式给出的可变字段（kind/publisher/grade/tags/content 等），
        省略的字段保留旧值；id 不变。新建时未给的字段用默认值。
        """
        title = str(title or "").strip()
        if not title:
            raise ValueError("source title 不能为空")
        if kind is not None and kind not in SOURCE_KINDS:
            raise ValueError("source kind 必须是 %s，收到 %r" % (SOURCE_KINDS, kind))
        if grade is not None and grade not in SOURCE_GRADES:
            raise ValueError("source grade 必须是 %s，收到 %r" % (SOURCE_GRADES, grade))
        published_s: str | None = None
        if published_at is not None and str(published_at).strip():
            d = to_date(published_at)
            if d is None:
                raise ValueError("published_at 必须是 YYYY-MM-DD，收到 %r" % (published_at,))
            published_s = d.isoformat()
        tags_s = ""
        if tags is not None:
            tags_s = ",".join(tags) if isinstance(tags, (list, tuple)) else str(tags)
        content_s = str(content or "")
        url_s = str(url or "").strip()
        publisher_s = str(publisher or "").strip()
        if url_s:
            old = self.conn.execute(
                "SELECT id FROM sources WHERE url=? ORDER BY id LIMIT 1", (url_s,)).fetchone()
        else:
            old = self.conn.execute(
                "SELECT id FROM sources WHERE url='' AND title=? AND publisher=?"
                " AND COALESCE(published_at,'')=COALESCE(?, '') ORDER BY id LIMIT 1",
                (title, publisher_s, published_s)).fetchone()
        if old is not None:
            sid = int(old["id"])
            now = now_iso()
            sets: list[str] = ["title=?", "updated_at=?"]
            args: list[Any] = [title, now]
            for col, val in (
                ("kind", kind),
                ("publisher", publisher_s if publisher is not None else None),
                ("url", url_s if url is not None else None),
                ("grade", grade), ("tags", tags_s if tags is not None else None),
                ("content", content_s if content is not None else None),
            ):
                if val is not None:
                    sets.append("%s=?" % col)
                    args.append(val)
            if published_at is not None:
                # 显式传空串表示清空日期；省略才表示保留。
                sets.append("published_at=?")
                args.append(published_s)
            args.append(sid)
            with self.conn:
                self.conn.execute(
                    "UPDATE sources SET %s WHERE id=?" % ", ".join(sets), args)
            return sid, False
        # fp 也用自然键，而不是把 grade/tags/content 等可变字段晒进去。
        fp = sha1_short(("url|" + url_s) if url_s else "|".join([
            "title", title, publisher_s, str(published_s or ""),
        ]), 20)
        now = now_iso()
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO sources(fp, kind, title, publisher, url, published_at, ingested_at,"
                " grade, tags, content, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (fp, kind or "note", title, publisher_s, url_s, published_s, now,
                 grade or "C", tags_s, content_s, now, now),
            )
        return int(cur.lastrowid or 0), True

    def source_get(self, sid: int) -> dict | None:
        return _row(self.conn.execute("SELECT * FROM sources WHERE id=?", (int(sid),)).fetchone())

    def source_find(self, *, url: str | None = None, title: str | None = None) -> dict | None:
        if url:
            row = self.conn.execute(
                "SELECT * FROM sources WHERE url=? ORDER BY id DESC LIMIT 1", (str(url),)).fetchone()
            if row is not None:
                return dict(row)
        if title:
            return _row(self.conn.execute(
                "SELECT * FROM sources WHERE title=? ORDER BY id DESC LIMIT 1",
                (str(title),)).fetchone())
        return None

    def source_list(self, *, kind: str | None = None, grade: str | None = None,
                    limit: int = 500) -> list[dict]:
        sql = "SELECT * FROM sources WHERE 1=1"
        args: list[Any] = []
        if kind:
            sql += " AND kind=?"
            args.append(kind)
        if grade:
            sql += " AND grade=?"
            args.append(grade)
        sql += " ORDER BY COALESCE(published_at, ingested_at) DESC, id DESC LIMIT ?"
        args.append(int(limit))
        return _rows(self.conn.execute(sql, args).fetchall())

    # ── evidence（原文证据 → 判断）───────────────────────────
    def evidence_add(self, node_key: str, source_id: int, *, stance: str = "supports",
                     quote: str = "", locator: str | None = None,
                     weight: float | None = None, note: str | None = None) -> tuple[int, bool]:
        if stance not in EVIDENCE_STANCES:
            raise ValueError("stance 必须是 %s，收到 %r" % (EVIDENCE_STANCES, stance))
        weight_v = 1.0
        if weight is not None:
            try:
                weight_v = float(weight)
            except (TypeError, ValueError):
                raise ValueError("weight 必须是 0..1 的数字")
            if not (0.0 <= weight_v <= 1.0):
                raise ValueError("weight 必须在 0..1，收到 %r" % weight)
        node_key = str(node_key or "").strip()
        if not node_key:
            raise ValueError("node_key 不能为空")
        if self.node_get(node_key) is None:
            raise KeyError("节点不存在：%s" % node_key)
        if self.source_get(int(source_id)) is None:
            raise KeyError("来源不存在：%s" % source_id)
        quote = str(quote or "")
        locator_s = str(locator or "")
        note_s = str(note or "")
        # QM-78 自然键：判断 + 来源 + 立场 + 原文引用；locator/weight/note 是可变字段。
        fp = sha1_short("|".join([
            node_key, str(int(source_id)), stance, quote,
        ]), 20)
        old = self.conn.execute(
            "SELECT id FROM evidence WHERE node_key=? AND source_id=? AND stance=? AND quote=?"
            " ORDER BY id LIMIT 1",
            (node_key, int(source_id), stance, quote)).fetchone()
        if old is not None:
            eid = int(old["id"])
            sets: list[str] = []
            args: list[Any] = []
            if locator is not None:
                sets.append("locator=?")
                args.append(locator_s)
            if weight is not None:
                sets.append("weight=?")
                args.append(weight_v)
            if note is not None:
                sets.append("note=?")
                args.append(note_s)
            if sets:
                args.append(eid)
                with self.conn:
                    self.conn.execute(
                        "UPDATE evidence SET %s WHERE id=?" % ", ".join(sets), args)
            return eid, False
        now = now_iso()
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO evidence(fp, node_key, source_id, stance, quote, locator, weight,"
                " note, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
                (fp, node_key, int(source_id), stance, quote, locator_s, weight_v, note_s, now),
            )
        return int(cur.lastrowid or 0), True

    def evidence_get(self, eid: int) -> dict | None:
        return _row(self.conn.execute(
            "SELECT e.*, s.title AS source_title, s.kind AS source_kind,"
            " s.url AS source_url, s.published_at AS source_published_at,"
            " s.grade AS source_grade, s.publisher AS source_publisher"
            " FROM evidence e LEFT JOIN sources s ON s.id=e.source_id WHERE e.id=?",
            (int(eid),)).fetchone())

    def evidence_list(self, *, node_key: str | None = None, source_id: int | None = None,
                      stance: str | None = None, limit: int = 500) -> list[dict]:
        sql = ("SELECT e.*, s.title AS source_title, s.kind AS source_kind,"
               " s.url AS source_url, s.published_at AS source_published_at,"
               " s.grade AS source_grade, s.publisher AS source_publisher"
               " FROM evidence e LEFT JOIN sources s ON s.id=e.source_id WHERE 1=1")
        args: list[Any] = []
        if node_key:
            sql += " AND e.node_key=?"
            args.append(node_key)
        if source_id is not None:
            sql += " AND e.source_id=?"
            args.append(int(source_id))
        if stance:
            sql += " AND e.stance=?"
            args.append(stance)
        sql += " ORDER BY e.id DESC LIMIT ?"
        args.append(int(limit))
        return _rows(self.conn.execute(sql, args).fetchall())

    # ── outcomes（结果 / 复盘）──────────────────────────────
    def outcome_add(self, node_key: str, *, horizon: str = "1Y",
                    evaluated_at: str | None = None, outcome: str = "",
                    return_pct: float | None = None,
                    benchmark_return_pct: float | None = None,
                    alpha_pct: float | None = None,
                    max_drawdown_pct: float | None = None,
                    catalyst_hit: bool | None = None,
                    note: str = "", source_id: int | None = None) -> tuple[int, bool]:
        """记录一次投研结果；同一 node/horizon/evaluated_at 幂等 upsert。"""
        if outcome not in OUTCOME_VALUES:
            raise ValueError("outcome 必须是 %s，收到 %r" % (OUTCOME_VALUES, outcome))
        node_key = str(node_key or "").strip()
        if not node_key:
            raise ValueError("node_key 不能为空")
        if self.node_get(node_key) is None:
            raise KeyError("节点不存在：%s" % node_key)

        def _num(v, name: str) -> float | None:
            if v is None or v == "":
                return None
            try:
                return float(v)
            except (TypeError, ValueError):
                raise ValueError("%s 必须是数字" % name)

        ret = _num(return_pct, "return_pct")
        bench = _num(benchmark_return_pct, "benchmark_return_pct")
        alpha = _num(alpha_pct, "alpha_pct")
        dd = _num(max_drawdown_pct, "max_drawdown_pct")
        if alpha is None and ret is not None and bench is not None:
            alpha = round(ret - bench, 6)
        if catalyst_hit is not None and isinstance(catalyst_hit, str):
            s = catalyst_hit.strip().lower()
            if s in ("1", "true", "yes", "y"):
                catalyst_hit = True
            elif s in ("0", "false", "no", "n"):
                catalyst_hit = False
            else:
                raise ValueError("catalyst_hit 必须是 bool 或 true/false")
        catalyst_i = None if catalyst_hit is None else (1 if catalyst_hit else 0)
        horizon = str(horizon or "1Y").strip() or "1Y"
        d = to_date(evaluated_at) if evaluated_at else datetime.now().date()
        if d is None:
            raise ValueError("evaluated_at 必须是 YYYY-MM-DD，收到 %r" % (evaluated_at,))
        evaluated_s = d.isoformat()
        sid = None
        if source_id is not None and str(source_id) != "":
            sid = int(source_id)
            if self.source_get(sid) is None:
                raise KeyError("来源不存在：%s" % source_id)
        fp = sha1_short("|".join([node_key, horizon, evaluated_s]), 20)
        old = self.conn.execute("SELECT id FROM outcomes WHERE fp=?", (fp,)).fetchone()
        if old is not None:
            oid = int(old["id"])
            with self.conn:
                self.conn.execute(
                    "UPDATE outcomes SET outcome=?, return_pct=?, benchmark_return_pct=?,"
                    " alpha_pct=?, max_drawdown_pct=?, catalyst_hit=?, note=?, source_id=?"
                    " WHERE id=?",
                    (outcome, ret, bench, alpha, dd, catalyst_i,
                     str(note or ""), sid, oid))
            return oid, False
        now = now_iso()
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO outcomes(fp, node_key, horizon, evaluated_at, outcome,"
                " return_pct, benchmark_return_pct, alpha_pct, max_drawdown_pct,"
                " catalyst_hit, note, source_id, created_at)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (fp, node_key, horizon, evaluated_s, outcome, ret, bench, alpha, dd,
                 catalyst_i, str(note or ""), sid, now))
        return int(cur.lastrowid or 0), True

    def outcome_get(self, oid: int) -> dict | None:
        return _row(self.conn.execute(
            "SELECT o.*, s.title AS source_title, s.grade AS source_grade,"
            " n.title AS node_title, n.claim AS node_claim"
            " FROM outcomes o LEFT JOIN sources s ON s.id=o.source_id"
            " LEFT JOIN nodes n ON n.key=o.node_key WHERE o.id=?",
            (int(oid),)).fetchone())

    def outcome_list(self, *, node_key: str | None = None,
                     horizon: str | None = None, limit: int = 500) -> list[dict]:
        sql = ("SELECT o.*, s.title AS source_title, s.grade AS source_grade,"
               " n.title AS node_title, n.claim AS node_claim"
               " FROM outcomes o LEFT JOIN sources s ON s.id=o.source_id"
               " LEFT JOIN nodes n ON n.key=o.node_key WHERE 1=1")
        args: list[Any] = []
        if node_key:
            sql += " AND o.node_key=?"
            args.append(node_key)
        if horizon:
            sql += " AND o.horizon=?"
            args.append(horizon)
        sql += " ORDER BY o.evaluated_at DESC, o.id DESC LIMIT ?"
        args.append(int(limit))
        return _rows(self.conn.execute(sql, args).fetchall())

    # ── counts ─────────────────────────────────────────────
    def counts(self) -> dict:
        q = lambda s: self.conn.execute(s).fetchone()[0]
        return {
            "nodes": q("SELECT COUNT(*) FROM nodes"),
            "edges": q("SELECT COUNT(*) FROM edges"),
            "uses": q("SELECT COUNT(*) FROM uses"),
            "asserts": q("SELECT COUNT(*) FROM asserts"),
            "candidates": q("SELECT COUNT(*) FROM candidates"),
            "findings": q("SELECT COUNT(*) FROM findings"),
            "reviews": q("SELECT COUNT(*) FROM reviews"),
            "impacts": q("SELECT COUNT(*) FROM impacts"),
            "sources": q("SELECT COUNT(*) FROM sources"),
            "evidence": q("SELECT COUNT(*) FROM evidence"),
            "outcomes": q("SELECT COUNT(*) FROM outcomes"),
        }

    def schema_version(self) -> str:
        return str(self.meta_get("schema_version", SCHEMA_VERSION))
