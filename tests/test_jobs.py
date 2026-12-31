# -*- coding: utf-8 -*-
"""0.4 jobs：白名单 / (job,date) 幂等 / 锁 / 暂停 / 派蜂落盘 / success_rate。"""
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from qmemory.core import jobs  # noqa: E402
from qmemory.core.store import Store  # noqa: E402


class TestJobs(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tmp.cleanup)
        self.db = str(Path(self.tmp.name) / ".qmemory" / "qMemory.db")
        self.st = Store(self.db)
        self.st.node_put("k", "一条判断", as_of="2026-12-20", falsified_by="x")
        self.st.close()

    def test_parse_when(self):
        w = jobs.parse_when("daily 08:30")
        self.assertEqual((w["freq"], w["hh"], w["mm"]), ("daily", 8, 30))
        w = jobs.parse_when("weekly mon 09:00")
        self.assertEqual(w["weekday"], 0)
        with self.assertRaises(ValueError):
            jobs.parse_when("every minute")

    def test_whitelist(self):
        with self.assertRaises(ValueError):
            jobs.add(self.db, "任意 shell", "daily 00:00", "rm")
        j = jobs.add(self.db, "巡检", "daily 00:00", "verify")
        self.assertEqual(j["cmd"], "verify")

    def test_tick_idempotent_per_day(self):
        jobs.add(self.db, "巡检", "daily 00:00", "verify")
        now = time.mktime((2026, 12, 31, 10, 0, 0, 0, 0, -1))
        r1 = jobs.tick(self.db, now=now)
        self.assertEqual(len(r1["ran"]), 1)
        self.assertEqual(r1["ran"][0]["status"], "ok")
        r2 = jobs.tick(self.db, now=now + 60)   # 同一天再 tick → 不再跑
        self.assertEqual(len(r2["ran"]), 0)

    def test_pause_and_lock(self):
        j = jobs.add(self.db, "巡检", "daily 00:00", "verify")
        jobs.set_active(self.db, j["id"], False)
        now = time.mktime((2026, 12, 31, 10, 0, 0, 0, 0, -1))
        self.assertEqual(len(jobs.tick(self.db, now=now)["ran"]), 0)
        jobs.set_active(self.db, j["id"], True)
        lock = Path(self.tmp.name) / ".qmemory" / "jobs" / "job.lock"
        lock.write_text("x")
        r = jobs.tick(self.db, now=now)
        self.assertEqual(r.get("skipped"), "lock")
        lock.unlink()
        self.assertEqual(len(jobs.tick(self.db, now=now)["ran"]), 1)

    def test_audit_job_orphan(self):
        """QM-62：runs.jsonl 里有 jobs.jsonl 没定义的 job → audit 第 12 条 job-orphan 开火。"""
        from qmemory.core import audit
        d = jobs.jobs_dir(self.db)
        d.mkdir(parents=True, exist_ok=True)
        (d / "runs.jsonl").write_text(
            json.dumps({"ts": "x", "job": "ghost", "status": "ok"}) + "\n", encoding="utf-8")
        st = Store(self.db)
        try:
            r = audit.run(st)
            self.assertIn("job-orphan", {x[0] for x in r["findings"]})
        finally:
            st.close()

    def test_success_rate_and_fanout(self):
        self.assertIsNone(jobs.success_rate(self.db))
        jobs.add(self.db, "巡检", "daily 00:00", "verify")
        jobs.tick(self.db, now=time.mktime((2026, 12, 31, 10, 0, 0, 0, 0, -1)))
        self.assertEqual(jobs.success_rate(self.db), 1.0)
        fx = jobs.fanout(self.db, "研究某个主题", targets=3)
        self.assertTrue(Path(fx["file"]).exists())
        self.assertEqual(len(jobs.fanout_list(self.db)), 1)


if __name__ == "__main__":
    unittest.main()
