# -*- coding: utf-8 -*-
"""0.9.1 可插拔 embedding provider。"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _base import TODAY, StoreCase  # noqa: E402

from qmemory.core import cli, embeddings, gate, recall  # noqa: E402


class TestEmbeddings(StoreCase):
    def _script(self, body: str) -> str:
        d = tempfile.mkdtemp(prefix="qmembed-")
        p = os.path.join(d, "embed.py")
        Path(p).write_text(body, encoding="utf-8")
        return p

    def _env(self, value: str | None):
        old = os.environ.get("QMEMORY_EMBEDDER_CMD")
        if value is None:
            os.environ.pop("QMEMORY_EMBEDDER_CMD", None)
        else:
            os.environ["QMEMORY_EMBEDDER_CMD"] = value
        def restore():
            if old is None:
                os.environ.pop("QMEMORY_EMBEDDER_CMD", None)
            else:
                os.environ["QMEMORY_EMBEDDER_CMD"] = old
        self.addCleanup(restore)

    def test_command_vector_and_dict(self):
        p = self._script("import json,sys\nprint(json.dumps([1, 2.5, 3]))\n")
        self._env('%s %s' % (sys.executable, p))
        emb = embeddings.get_embedder()
        self.assertEqual(emb("x"), [1.0, 2.5, 3.0])
        p2 = self._script('import json,sys\nprint(json.dumps({"embedding":[0.5]}))\n')
        self._env('%s %s' % (sys.executable, p2))
        self.assertEqual(embeddings.get_embedder()("x"), [0.5])

    def test_bad_output_raises(self):
        p = self._script("print('not json')\n")
        self._env('%s %s' % (sys.executable, p))
        emb = embeddings.get_embedder()
        with self.assertRaises(ValueError):
            emb("x")
        p2 = self._script("print('[1, \"x\"]')\n")
        self._env('%s %s' % (sys.executable, p2))
        with self.assertRaises(ValueError):
            embeddings.get_embedder()("x")

    def test_recall_uses_cosine(self):
        p = self._script("print('[1.0, 0.0]')\n")
        self._env('%s %s' % (sys.executable, p))
        self.add("a", "alpha 判断", trigger="alpha")
        rows = recall.recall(self.store, "alpha", k=3, record_shown=False,
                             embedder=embeddings.get_embedder())
        self.assertTrue(rows)
        self.assertAlmostEqual(rows[0]["parts"]["cosine"], 1.0, 6)
        self.assertEqual(rows[0]["via"], "text")

    def test_gate_falls_back_when_provider_fails(self):
        self._env("this-command-does-not-exist-qmemory")
        self.add("a", "alpha 判断", trigger="alpha")
        text, meta = gate.turn_scoped_meta([("project", self.store)], "alpha", today=TODAY)
        self.assertIn("【qMemory 回想】", text)
        self.assertIn("a", text)
        self.assertEqual(meta["form"], "gate")

    def test_cli_search_uses_provider(self):
        p = self._script("print('[1.0]')\n")
        self._env('%s %s' % (sys.executable, p))
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            db = os.path.join(d, ".qmemory", "qMemory.db")
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = cli.main(["--db", db, "add", "alpha 判断", "--trigger", "alpha",
                               "--as-of", "2026-12-20", "--falsified-by", "反例"])
            self.assertEqual(rc, 0, err.getvalue())
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = cli.main(["--db", db, "search", "alpha", "--json"])
            self.assertEqual(rc, 0, err.getvalue())
            rows = json.loads(out.getvalue())
            self.assertTrue(rows)
            self.assertAlmostEqual(rows[0]["parts"]["cosine"], 1.0, 6)


if __name__ == "__main__":
    unittest.main()
