# -*- coding: utf-8 -*-
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import ROOT  # noqa: E402

from qmemory.core import bench  # noqa: E402

CORPUS = os.path.join(ROOT, "bench", "corpus.jsonl")
GOLDEN = os.path.join(ROOT, "bench", "golden.jsonl")
HARD = os.path.join(ROOT, "bench", "golden_hard.jsonl")


class TestBench(unittest.TestCase):
    def test_load_jsonl(self):
        rows = bench.load_jsonl(CORPUS)
        self.assertEqual(len(rows), 36)
        self.assertIn("key", rows[0])
        self.assertEqual(len(bench.load_jsonl(GOLDEN)), 36)

    def test_bench_default_threshold(self):
        res = bench.run(CORPUS, GOLDEN)
        self.assertEqual(res["n"], 36)
        self.assertEqual(res["corpus"], 36)
        self.assertGreaterEqual(res["recall@1"], 0.95)
        self.assertEqual(res["recall@3"], 1.0)
        self.assertGreaterEqual(res["mrr"], 0.95)
        self.assertEqual(res["misses"], [])

    def test_bench_hard_set(self):
        res = bench.run(CORPUS, HARD)
        self.assertEqual(res["n"], 10)
        self.assertGreaterEqual(res["recall@3"], 0.9)

    def test_format_table(self):
        res = bench.run(CORPUS, GOLDEN)
        txt = bench.format_table(res)
        self.assertIn("recall@1", txt)
        self.assertIn("MRR", txt)
        self.assertIn("100.0%", txt)

    def test_write_markdown(self):
        res = bench.run(CORPUS, GOLDEN)
        with tempfile.TemporaryDirectory() as d:
            p = bench.write_markdown(res, Path(d) / "BENCHMARK.md")
            s = p.read_text(encoding="utf-8")
            self.assertIn("recall@3", s)
            self.assertIn("qmemory bench", s)


if __name__ == "__main__":
    unittest.main()
