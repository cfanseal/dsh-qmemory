# -*- coding: utf-8 -*-
"""dsh-qMemory —— 会自我校验、可量化的记忆星图（项目内记忆管理）。

包结构：
    qmemory.core    —— 核心实现（store / graph / recall / feedback / revise / verify /
                        emerge / score / audit / export / ui / gate / bench / cli）
    qmemory.plugin  —— DSH 薄壳插件（cordis.patch.yml / package.json / lib/index.js / install.py）

用法：
    from qmemory import QMemory, QMemoryClient   # 0.12 本地 SDK / 本地 HTTP SDK
    from qmemory.core import Store, recall          # 直接用核心 API
    from qmemory.core.store import Store
    或者命令行：qmemory <子命令>（entry point → qmemory.core.cli:main）
"""

from .core import __version__
from .core import (audit, bench, config, emerge, export, feedback, gate, graph,
                   recall, revise, score, ui, util, verify)
from .core.cli import main
from .core.sdk import QMemory, QMemoryClient, QMemoryClientError
from .core.store import Store

__author__ = "quickstudy (Thomas Yang)"
__license__ = "MIT"

__all__ = [
    "__version__", "__author__", "__license__", "main", "QMemory", "QMemoryClient",
    "QMemoryClientError", "Store",
    "audit", "bench", "config", "emerge", "export", "feedback", "gate",
    "graph", "recall", "revise", "score", "ui", "util", "verify",
]
