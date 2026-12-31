# -*- coding: utf-8 -*-
"""Context View 的 Source / Strategy / Budget 层（0.9.3）。

把 gate 原先混在一起的“取源 → 召回 → 融合 → 预算”拆开，便于多域/外部
provider/新的注入视图复用；默认输出与原 gate 保持一致。
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from . import embeddings, recall as recall_mod, scopes


@dataclass
class Source:
    """一个记忆域（project/shared/profile/harness），只负责提供 store。"""
    kind: str
    store: Any

    def counts(self) -> dict:
        return self.store.counts()


@dataclass
class RRFStrategy:
    """多域结果融合策略：加权 RRF（Σ w/(60+rank)）。"""
    weights: dict | None = None

    def merge(self, per_rows):
        w = dict(scopes.WEIGHTS)
        w.update(self.weights or {})
        return scopes.rrf_merge(per_rows, weights=w)

    def collect(self, sources, query: str, *, per_scope: dict | None = None):
        per = dict(scopes.K)
        per.update(per_scope or {})
        counts: dict[str, dict] = {}
        per_rows = []
        emb = embeddings.get_embedder()
        for src in sources:
            counts[src.kind] = src.counts()
            rows = []
            if query:
                try:
                    rows = recall_mod.recall(
                        src.store, query, k=per.get(src.kind, 2), record_shown=True,
                        scope=scopes.allowed_scope(src.kind), embedder=emb)
                except Exception:  # noqa: BLE001
                    # 外部 embedding provider 失败不能让整轮注入消失。
                    rows = recall_mod.recall(
                        src.store, query, k=per.get(src.kind, 2), record_shown=True,
                        scope=scopes.allowed_scope(src.kind))
            per_rows.append((src.kind, rows))
        return counts, self.merge(per_rows)


def estimate_tokens(text: str) -> int:
    """轻量、保守的 token 估算（不引入 tokenizer 依赖）。"""
    s = str(text or "")
    cjk = sum(1 for ch in s if "\u4e00" <= ch <= "\u9fff")
    other = len(s) - cjk
    return int(cjk + math.ceil(other / 4.0))


def fit_lines(lines: list[str], *, max_chars: int, max_tokens: int | None) -> list[str]:
    """在保留头/尾的情况下，从尾部裁剪正文行以适配 token 预算。"""
    out = list(lines)
    if max_tokens is None:
        return out
    # 约定：首行 head；最后两行 rule/footer；中间是内容行。
    while len(out) > 3 and estimate_tokens("\n".join(out)) > int(max_tokens):
        out.pop(-3)
    return out
