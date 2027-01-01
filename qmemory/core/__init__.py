# -*- coding: utf-8 -*-
"""qmemory.core —— 核心实现（在同一个子包里按职责分六层）。

存储：store / util / config
星图：graph
回路：recall / feedback / revise / verify / emerge
量化：score / audit / bench
观察/接口：export / ui / gate / admin / console_ui
公开入口：cli / sdk

依赖方向只允许「上层 → 下层」（见 docs/STRUCTURE.md）。
"""

__version__ = "0.12.0"
