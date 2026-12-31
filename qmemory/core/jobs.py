# -*- coding: utf-8 -*-
"""定时任务 / 派蜂（0.4）：jobs 不是记忆 —— 不进 nodes（不污染星图/6 指标）。

- 存 `.qmemory/jobs/`：jobs.jsonl（定义）/ runs.jsonl（执行）/ fanout/*.json（派蜂请求）
- 触发点：**没有 tick / daemon**（R03 QM-32）—— 挂在 `session/event` 上：`qmemory job tick`
  （有消息才跑；due 且 `(job, date)` 未成功才跑，错过可补跑一次）
- 锁：拿到锁就跑、跑完释放；拿不到（别人持有）才跳过（QM-37 语义修正）
- 白名单：verify / refresh / bench / export / gate（没有 report）
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from .util import now_iso, sha1_short

WHITELIST = ("verify", "refresh", "bench", "export", "gate")
_WHEN = re.compile(r"^(daily|weekly)\s+(?:([a-z0-9]+)\s+)?(\d{1,2}):(\d{2})$", re.I)
_DAYS = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}
LOCK_STALE_SEC = 120


def jobs_dir(db_path) -> Path | None:
    if not db_path or str(db_path) == ":memory:":
        return None
    return Path(str(db_path)).parent / "jobs"


def parse_when(when: str) -> dict:
    """'daily 08:30' / 'weekly 1 09:00' / 'weekly mon 09:00' → {freq, weekday, hh, mm}."""
    m = _WHEN.match(str(when or "").strip())
    if not m:
        raise ValueError("when 格式：'daily HH:MM' 或 'weekly D HH:MM'（D=0-6 或 mon..sun）")
    freq, day, hh, mm = m.group(1).lower(), m.group(2), int(m.group(3)), int(m.group(4))
    weekday = None
    if freq == "weekly":
        if day is None:
            raise ValueError("weekly 需要 weekday：'weekly 1 09:00'")
        d = str(day).lower()
        weekday = _DAYS.get(d)
        if weekday is None:
            if not d.isdigit() or not (0 <= int(d) <= 6):
                raise ValueError("weekday 必须是 0-6 或 mon..sun")
            weekday = int(d)
    if not (0 <= hh <= 23 and 0 <= mm <= 59):
        raise ValueError("时间不合法：%s" % when)
    return {"freq": freq, "weekday": weekday, "hh": hh, "mm": mm}


def _read_jsonl(p: Path) -> list[dict]:
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


def _append_jsonl(p: Path, row: dict) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def list_jobs(db_path) -> list[dict]:
    d = jobs_dir(db_path)
    if d is None:
        return []
    return _read_jsonl(d / "jobs.jsonl")


def get_job(db_path, jid: str) -> dict | None:
    for j in list_jobs(db_path):
        if j.get("id") == jid:
            return j
    return None


def add(db_path, name: str, when: str, cmd: str) -> dict:
    if cmd not in WHITELIST:
        raise ValueError("job 白名单：%s（收到 %r）" % (WHITELIST, cmd))
    w = parse_when(when)
    jid = sha1_short(name + "|" + when + "|" + cmd, 8)
    row = {"id": jid, "name": name, "when": when, "cmd": cmd, "active": True,
           "spec": w, "created_at": now_iso()}
    d = jobs_dir(db_path)
    if d is None:
        raise ValueError("这个库没有磁盘位置（:memory:），不能挂 job")
    _append_jsonl(d / "jobs.jsonl", row)
    return row


def set_active(db_path, jid: str, active: bool) -> dict | None:
    """job 是 append-only：暂停用一行覆盖（读时取最后一条同名 id 的 active）。"""
    d = jobs_dir(db_path)
    if d is None or get_job(db_path, jid) is None:
        return None
    row = dict(get_job(db_path, jid) or {})
    row["active"] = bool(active)
    row["updated_at"] = now_iso()
    _append_jsonl(d / "jobs.jsonl", row)
    return row


def _is_due(spec: dict, now: time.struct_time) -> bool:
    if (now.tm_hour, now.tm_min) < (int(spec.get("hh", 0)), int(spec.get("mm", 0))):
        return False
    if spec.get("freq") == "weekly" and spec.get("weekday") is not None:
        return (now.tm_wday == int(spec["weekday"]))
    return True


def _done_today(runs: list[dict], jid: str, date_s: str) -> bool:
    return any(r.get("job") == jid and r.get("date") == date_s and r.get("status") == "ok"
               for r in runs)


def _acquire_lock(d: Path):
    """文件锁：O_EXCL 建 job.lock；拿不到（还在、且新鲜）→ False。"""
    lock = d / "job.lock"
    try:
        fd = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        return lock
    except FileExistsError:
        try:
            if time.time() - lock.stat().st_mtime > LOCK_STALE_SEC:
                lock.unlink()
                return _acquire_lock(d)
        except OSError:
            pass
        return None


def tick(db_path, now: float | None = None, *, dry: bool = False, timeout: int = 120) -> dict:
    """到点且 (job,date) 未成功的 job → 跑（白名单子命令）。返回 {ran:[...], skipped}。"""
    d = jobs_dir(db_path)
    if d is None:
        return {"ran": [], "skipped": "no-disk"}
    now = time.time() if now is None else now
    st = time.localtime(now)
    date_s = time.strftime("%Y-%m-%d", st)
    jobs = list_jobs(db_path)
    # 同 id 最后一条为准（暂停覆盖）
    latest: dict[str, dict] = {}
    for j in jobs:
        latest[j["id"]] = j
    runs = _read_jsonl(d / "runs.jsonl")
    todo = [j for j in latest.values()
            if j.get("active", True) and _is_due(j.get("spec") or parse_when(j["when"]), st)
            and not _done_today(runs, j["id"], date_s)]
    if dry or not todo:
        return {"ran": [], "due": len(todo), "dry": bool(dry)}
    lock = _acquire_lock(d)
    if lock is None:
        return {"ran": [], "skipped": "lock"}
    ran = []
    try:
        for j in todo:
            t0 = time.time()
            status = "error"
            detail = ""
            try:
                ps = subprocess.run(
                    [sys.executable, "-X", "utf8", "-m", "qmemory", j["cmd"],
                     "--db", str(db_path)],
                    capture_output=True, text=True, encoding="utf-8", errors="replace",
                    timeout=timeout,
                )
                status = "ok" if ps.returncode == 0 else "error"
                detail = (ps.stderr or ps.stdout or "")[:200].replace("\n", " ")
            except Exception as e:  # noqa: BLE001
                detail = str(e)[:200]
            row = {"ts": now_iso(), "job": j["id"], "name": j.get("name"),
                   "date": date_s, "status": status,
                   "ms": int((time.time() - t0) * 1000), "detail": detail}
            _append_jsonl(d / "runs.jsonl", row)
            ran.append(row)
    finally:
        try:
            lock.unlink()
        except OSError:
            pass
    return {"ran": ran}


def runs(db_path, jid: str | None = None, n: int = 20) -> list[dict]:
    d = jobs_dir(db_path)
    if d is None:
        return []
    rows = _read_jsonl(d / "runs.jsonl")
    if jid:
        rows = [r for r in rows if r.get("job") == jid]
    return rows[-int(n):]


def success_rate(db_path) -> float | None:
    """jobs 成功率 = status==ok 的 run 数 / 全部 run 数；没有 run → None。"""
    d = jobs_dir(db_path)
    if d is None:
        return None
    rows = _read_jsonl(d / "runs.jsonl")
    if not rows:
        return None
    ok = sum(1 for r in rows if r.get("status") == "ok")
    return round(ok / len(rows), 4)


# ── 派蜂（fanout）：只落请求文件，不强依赖宿主 API（QM-41） ──────────

def fanout(db_path, task: str, targets: int = 1, *, budget: str = "") -> dict:
    d = jobs_dir(db_path)
    if d is None:
        raise ValueError("这个库没有磁盘位置（:memory:）")
    fid = sha1_short(task + "|" + str(time.time()), 8)
    rec = {"id": fid, "task": task, "targets": int(targets), "budget": budget,
           "created_at": now_iso(), "status": "pending"}
    p = d / "fanout" / (fid + ".json")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"file": str(p), **rec}


def fanout_list(db_path) -> list[dict]:
    d = jobs_dir(db_path)
    if d is None:
        return []
    fd = d / "fanout"
    if not fd.is_dir():
        return []
    out = []
    for p in sorted(fd.glob("*.json")):
        try:
            out.append(json.loads(p.read_text(encoding="utf-8")))
        except ValueError:
            continue
    return out
