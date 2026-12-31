# -*- coding: utf-8 -*-
"""独立审计台账：`.qmemory/audit.log`（JSONL + 前后 sha 链，QM-51）。

每行：{"ts","action","...", "prev": 上一条 sha, "sha": sha1(prev+"|"+body)}
—— 写操作（CLI / admin）过一遍，链可校验（verify_chain）。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .util import now_iso


def log_path(db_path) -> Path | None:
    if not db_path or str(db_path) == ":memory:":
        return None
    return Path(str(db_path)).parent / "audit.log"


def _last_sha(path: Path) -> str:
    try:
        last = ""
        with path.open("r", encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    last = line
        if last:
            return json.loads(last).get("sha") or ""
    except Exception:  # noqa: BLE001
        pass
    return ""


def append(db_path, action: str, **fields) -> dict | None:
    """追加一行审计台账（链式 sha）。db 是 :memory: 时无声返回 None。"""
    p = log_path(db_path)
    if p is None:
        return None
    prev = _last_sha(p)
    rec = {"ts": now_iso(), "action": action}
    for k, v in fields.items():
        rec[k] = v
    body = json.dumps(rec, ensure_ascii=False, sort_keys=True)
    rec["prev"] = prev
    rec["sha"] = hashlib.sha1((prev + "|" + body).encode("utf-8")).hexdigest()
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def tail(db_path, n: int = 20) -> list[dict]:
    p = log_path(db_path)
    if p is None or not p.exists():
        return []
    rows: list[dict] = []
    with p.open("r", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    continue
    return rows[-int(n):]


def verify_chain(db_path) -> dict:
    """校验 sha 链：返回 {ok, n, broken_at}。"""
    p = log_path(db_path)
    if p is None or not p.exists():
        return {"ok": True, "n": 0, "broken_at": None}
    prev = ""
    n = 0
    for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        rec = json.loads(line)
        got = rec.pop("sha", "")
        rec.pop("prev", None)
        want = hashlib.sha1((prev + "|" + json.dumps(rec, ensure_ascii=False, sort_keys=True))
                            .encode("utf-8")).hexdigest()
        if got != want:
            return {"ok": False, "n": n, "broken_at": i}
        prev = got
        n += 1
    return {"ok": True, "n": n, "broken_at": None}
