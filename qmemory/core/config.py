# -*- coding: utf-8 -*-
"""路径约定：默认 DB 放在项目根的 .qmemory/qMemory.db。

优先级：显式参数 > 环境变量 QMEMORY_DB > 从 cwd 向上找到的最近 .qmemory/ 目录 > cwd/.qmemory/
项目内记忆：每个项目一份 DB，不跨项目共享。
"""
from __future__ import annotations

import os
from pathlib import Path

ENV_DB = "QMEMORY_DB"
DIR_NAME = ".qmemory"
DB_NAME = "qMemory.db"
LEGACY_DB_NAME = "qmemory.db"   # 0.1 的旧文件名；存在时自动迁到 DB_NAME
MAX_UP = 6


def _db_in(d: Path) -> Path:
    """目录里取库文件：新名优先；只有旧名 qmemory.db 时自动迁移到 qMemory.db。"""
    new, old = d / DB_NAME, d / LEGACY_DB_NAME
    if not new.exists() and old.exists():
        try:
            old.rename(new)
        except OSError:
            return old
    return new


def default_db_path(cwd=None) -> Path:
    env = os.environ.get(ENV_DB, "").strip()
    if env:
        return Path(env).expanduser()
    cur = Path(cwd or os.getcwd()).resolve()
    chain = [cur] + list(cur.parents)[:MAX_UP]
    for p in chain:
        if (p / DIR_NAME).is_dir():
            return _db_in(p / DIR_NAME)
    return cur / DIR_NAME / DB_NAME


def resolve_db(path=None) -> Path:
    """统一入口：显式路径（相对 cwd 解析）→ 环境变量 → 默认项目内路径。"""
    if path:
        return Path(path).expanduser()
    return default_db_path()


def prepare(path: str | Path) -> str:
    """确保父目录存在；':memory:' 原样返回。"""
    if str(path) == ":memory:":
        return ":memory:"
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    return str(p)
