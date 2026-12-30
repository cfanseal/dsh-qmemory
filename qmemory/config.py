# -*- coding: utf-8 -*-
"""路径约定：默认 DB 放在项目根的 .qmemory/qmemory.db。

优先级：显式参数 > 环境变量 QMEMORY_DB > 从 cwd 向上找到的最近 .qmemory/ 目录 > cwd/.qmemory/
项目内记忆：每个项目一份 DB，不跨项目共享。
"""
from __future__ import annotations

import os
from pathlib import Path

ENV_DB = "QMEMORY_DB"
DIR_NAME = ".qmemory"
DB_NAME = "qmemory.db"
MAX_UP = 6


def default_db_path(cwd=None) -> Path:
    env = os.environ.get(ENV_DB, "").strip()
    if env:
        return Path(env).expanduser()
    cur = Path(cwd or os.getcwd()).resolve()
    chain = [cur] + list(cur.parents)[:MAX_UP]
    for p in chain:
        if (p / DIR_NAME).is_dir():
            return p / DIR_NAME / DB_NAME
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
