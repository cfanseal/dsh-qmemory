# -*- coding: utf-8 -*-
"""小工具：时间、分词、文件名、哈希。只用标准库。"""
from __future__ import annotations

import hashlib
import re
from datetime import date, datetime

_CJK_RUN = re.compile(r"[\u4e00-\u9fff]+")
_WORD = re.compile(r"[a-z0-9_]+")
_SPLIT_LIST = re.compile(r"[,，;；]+")
_BAD_FN = re.compile(r'[<>:"/\\|?*\s]+')


def now_iso() -> str:
    """当前本地时间，形如 2026-12-30 19:30:00（秒级）。"""
    return datetime.now().replace(microsecond=0).isoformat(sep=" ")


def today_iso() -> str:
    """今天（本地），YYYY-MM-DD。"""
    return date.today().isoformat()


def to_date(v):
    """把 '2026-12-30' / '2026-12-30 19:00:00' / date / datetime / None 转成 date | None。"""
    if v is None or v == "":
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    try:
        return date.fromisoformat(str(v).strip()[:10])
    except ValueError:
        return None


def as_list(v) -> list[str]:
    """把 'a,b' / ['a','b'] / None 规整成去空字符串列表。"""
    if v is None:
        return []
    if isinstance(v, str):
        return [x.strip() for x in _SPLIT_LIST.split(v) if x.strip()]
    out = []
    for x in v:
        s = str(x).strip()
        if s:
            out.append(s)
    return out


def join_tags(v) -> str:
    """规整成逗号分隔字符串（存库形态）。"""
    return ",".join(as_list(v))


def tokenize(text: str) -> list[str]:
    """中英混排分词：英文/数字按词（小写），中文按 2-gram（单字保留）。"""
    if not text:
        return []
    s = str(text).lower()
    toks: list[str] = []
    for m in _WORD.finditer(s):
        w = m.group()
        if len(w) >= 2:
            toks.append(w)
    for m in _CJK_RUN.finditer(s):
        run = m.group()
        if len(run) == 1:
            toks.append(run)
        else:
            for i in range(len(run) - 1):
                toks.append(run[i:i + 2])
    return toks


def safe_filename(key: str) -> str:
    """把知识 key 变成跨平台安全的文件名（不带扩展名）。"""
    s = _BAD_FN.sub("_", str(key)).strip("._")
    return s or "node"


def sha1_short(text: str, n: int = 12) -> str:
    """确定性短哈希：候选用 fingerprint、finding 用 fid。"""
    return hashlib.sha1(str(text).encode("utf-8")).hexdigest()[:n]


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def pct(x) -> str:
    """比例 → '83.3%'；None → '—'。"""
    if x is None:
        return "—"
    return "%.1f%%" % (float(x) * 100.0)
