# -*- coding: utf-8 -*-
"""可插拔本地 embedding provider（0.9.1）。

零第三方依赖：用户通过环境变量提供一个本地命令，qMemory 把待编码文本写到它的 stdin，
从 stdout 读取 JSON 数字数组（或 {"embedding": [...]}）。命令按 shlex 拆参数、不走 shell。

    QMEMORY_EMBEDDER_CMD = "python C:/tools/embed.py"
    QMEMORY_EMBEDDER_TIMEOUT = 8

没有配置时 get_embedder() 返回 None，recall 完全走原词面/边/亮度路径。
"""
from __future__ import annotations

import json
import math
import os
import shlex
import subprocess

from .util import sha1_short

_CACHE: dict[str, list[float]] = {}
_MAX_CACHE = 4096


def _vector_of(data) -> list[float]:
    if isinstance(data, dict):
        data = data.get("embedding")
    if not isinstance(data, list) or not data:
        raise ValueError("embedding 命令必须输出非空 JSON 数字数组")
    out = []
    for x in data:
        if isinstance(x, bool) or not isinstance(x, (int, float)):
            raise ValueError("embedding 含非数字项：%r" % (x,))
        f = float(x)
        if not math.isfinite(f):
            raise ValueError("embedding 含非有限数：%r" % (x,))
        out.append(f)
    return out


def command_embedder(command: str | None = None, timeout: float | None = None):
    """返回一个 text -> list[float] 的 callable；未配置返回 None。"""
    cmd = (command if command is not None else os.environ.get("QMEMORY_EMBEDDER_CMD", "")).strip()
    if not cmd:
        return None
    if os.name == "nt":
        parts = shlex.split(cmd, posix=False)
        parts = [p[1:-1] if len(p) >= 2 and p[0] in "\"'" and p[-1] == p[0] else p
                 for p in parts]
    else:
        parts = shlex.split(cmd)
    if not parts:
        return None
    try:
        tmo = float(timeout if timeout is not None
                    else os.environ.get("QMEMORY_EMBEDDER_TIMEOUT", "8"))
    except (TypeError, ValueError):
        tmo = 8.0
    if tmo <= 0:
        tmo = 8.0

    def embed(text: str) -> list[float]:
        key = sha1_short(" ".join(parts) + "|" + str(text), 20)
        hit = _CACHE.get(key)
        if hit is not None:
            return hit
        try:
            r = subprocess.run(
                parts, input=str(text), text=True, capture_output=True, timeout=tmo,
                encoding="utf-8", errors="replace",
            )
        except FileNotFoundError:
            raise RuntimeError("embedding 命令不存在：%s" % parts[0])
        except subprocess.TimeoutExpired:
            raise RuntimeError("embedding 命令超时（%.1fs）" % tmo)
        if r.returncode != 0:
            raise RuntimeError("embedding 命令失败（exit %s）：%s" % (
                r.returncode, (r.stderr or "").strip()[:200]))
        try:
            data = json.loads(r.stdout)
        except ValueError as e:
            raise ValueError("embedding 输出不是 JSON：%s" % e)
        vec = _vector_of(data)
        if len(_CACHE) >= _MAX_CACHE:
            _CACHE.clear()
        _CACHE[key] = vec
        return vec

    return embed


def get_embedder():
    """读当前环境配置；便于测试时刷新。"""
    return command_embedder()
