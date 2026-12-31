# -*- coding: utf-8 -*-
"""路径约定：默认 DB 放在项目根的 .qmemory/qMemory.db。

优先级：显式 --db > 显式 cwd（项目路由）> 环境变量 QMEMORY_DB > 从 cwd 向上找 > cwd/.qmemory/
项目内记忆：每个项目一份 DB，不跨项目共享。
多域（0.3）：用户级 `~/.qmemory/` 放 profile.db / shared.db / harness/<id>.db（QMEMORY_HOME 可覆盖）。

⚠ QM-23：只有「含 scope.json 或 qMemory.db」的 .qmemory 才算**项目域** ——
   否则 `~/.qmemory/` 会被当成任何 home 下项目（没有自己 .qmemory 的）的项目库。
"""
from __future__ import annotations

import os
import re
from pathlib import Path

ENV_DB = "QMEMORY_DB"
ENV_HOME = "QMEMORY_HOME"
ENV_HARNESS = "QMEMORY_HARNESS"

DIR_NAME = ".qmemory"
DB_NAME = "qMemory.db"
LEGACY_DB_NAME = "qmemory.db"   # 0.1 的旧文件名；存在时自动迁到 DB_NAME
SCOPE_FILE = "scope.json"
MAX_UP = 6

HARNESS_RE = re.compile(r"^[a-z0-9._-]{1,32}$")


def home_dir() -> Path:
    """用户级目录：QMEMORY_HOME 或 ~/.qmemory（QM-34 harness 白名单的基础）。"""
    env = os.environ.get(ENV_HOME, "").strip()
    return Path(env).expanduser() if env else Path.home() / DIR_NAME


def _is_project_dir(p: Path) -> bool:
    d = p / DIR_NAME
    if not d.is_dir():
        return False
    return ((d / SCOPE_FILE).is_file() or (d / DB_NAME).exists()
            or (d / LEGACY_DB_NAME).exists())


def find_project_root(cwd=None) -> Path | None:
    """向上找最近的项目域根（没有 scope.json / qMemory.db 的 .qmemory 不算）。"""
    cur = Path(cwd or os.getcwd()).resolve()
    for p in [cur] + list(cur.parents)[:MAX_UP]:
        if _is_project_dir(p):
            return p
    return None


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
    root = find_project_root(cur)
    if root is not None:
        return _db_in(root / DIR_NAME)
    return cur / DIR_NAME / DB_NAME


def resolve_db(path=None, cwd=None) -> Path:
    """统一入口：显式 --db > 显式 cwd（项目路由）> QMEMORY_DB > 默认。"""
    if path:
        return Path(path).expanduser()
    if cwd is not None:
        root = find_project_root(cwd)
        if root is not None:
            return _db_in(root / DIR_NAME)
    return default_db_path(cwd)


def harness_id() -> str | None:
    """QMEMORY_HARNESS：没设 / 不合法 → None（缺省不读 harness 域，QM-34）。"""
    v = (os.environ.get(ENV_HARNESS) or "").strip().lower()
    if not v or not HARNESS_RE.match(v):
        return None
    return v


def harness_db(hid: str) -> Path:
    """harness 域库路径：id 白名单 + 解析后必须落在 <home>/harness/ 内。"""
    if not hid or not HARNESS_RE.match(hid):
        raise ValueError("harness id 非法：%r（只允许 [a-z0-9._-]{1,32}）" % (hid,))
    base = (home_dir() / "harness").resolve()
    p = (base / (hid + ".db")).resolve()
    if base not in p.parents:
        raise ValueError("harness id 越界：%r" % hid)
    return p


def prepare(path: str | Path) -> str:
    """确保父目录存在；':memory:' 原样返回。"""
    if str(path) == ":memory:":
        return ":memory:"
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    return str(p)
