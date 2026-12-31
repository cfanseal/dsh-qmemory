# -*- coding: utf-8 -*-
"""qmemory.core —— 核心实现（在同一个子包里按职责分六层）。

存储：store / util / config
星图：graph
回路：recall / feedback / revise / verify / emerge
量化：score / audit / bench
观察：export / ui / gate
入口：cli

依赖方向只允许「上层 → 下层」（见 docs/STRUCTURE.md）。
"""

__version__ = "0.10.0"
