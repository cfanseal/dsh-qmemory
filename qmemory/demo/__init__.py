# -*- coding: utf-8 -*-
"""Public demo dataset shipped inside the qMemory package."""

from pathlib import Path

DEMO_VERSION = "1.0.0"
DEMO_SQL = Path(__file__).with_name("qmemory-demo.sql")

__all__ = ["DEMO_SQL", "DEMO_VERSION"]
