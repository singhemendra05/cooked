import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date, timedelta
from unittest import mock

from tests.helpers import ts, temp_db
import cooked
import stats
import winapi
from db import Database
from tracker import Recorder


def add(db, day, h1, h2, app="VS Code"):
    i = db.start_session(app, ts(day.year, day.month, day.day, h1))
    db.set_end(i, ts(day.year, day.month, day.day, h2))


class PersistenceTests(unittest.TestCase):
    def test_restart_continues_the_same_day(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = os.path.join(tmp.name, "p.db")
        t = ts(2024, 5, 1, 10)
        db = Database(path); rec = Recorder(db)
        for i in range(61):
            rec.tick(t + i, "VS Code", 0)
        rec.close(); db.close()            # "reboot"
        db = Database(path); rec = Recorder(db)
        for i in range(3600, 3661):
            rec.tick(t + i, "VS Code", 0)
        rec.close()
        s = stats.build_day(db, date(2024, 5, 1))
        self.assertAlmostEqual(s["total"], 120, delta=2)
        db.close()

    def test_in_progress_session_visible_without_closing(self):
        tmp, db = temp_db()
        self.addCleanup(tmp.cleanup)
        rec = Recorder(db)
        t = ts(2024, 5, 1, 10)
        for i in range(30):
            rec.tick(t + i, "A", 0)
        reader = Database(db.conn.execute("PRAGMA database_list").fetchone()[2])
        total = stats.build_day(reader, date(2024, 5, 1))["total"]
        self.assertGreaterEqual(total, 27)   # still open, but already counted
        reader.close(); db.close()


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp, self.db = temp_db()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.db.close)

    def test_empty(self):
        h = stats.build_history(self.db, date(2024, 5, 10))
        self.assertEqual(h["days"], [])
        self.assertIsNone(h["average_seconds"])

    def test_days_gaps_average_streak(self):
        today = date(2024, 5, 10)
        add(self.db, date(2024, 5, 6), 10, 12)           # 2h
        add(self.db, date(2024, 5, 8), 10, 14)           # 4h  (7th is not tracked)
        add(self.db, date(2024, 5, 9), 10, 11)           # 1h
        h = stats.build_history(self.db, today)
        days = {d["date"]: d for d in h["days"]}
        self.assertEqual(h["days"][0]["date"], "2024-05-10")   # newest first
        self.assertEqual(len(h["days"]), 5)                    # 6th..10th
        self.assertFalse(days["2024-05-07"]["tracked"])
        self.assertFalse(days["2024-05-10"]["tracked"])        # today, nothing yet
        self.assertEqual(days["2024-05-08"]["total"], 4 * 3600)
        self.assertEqual(days["2024-05-08"]["top_app"], "VS Code")
        self.assertEqual(h["tracked_days"], 3)
        self.assertEqual(h["average_seconds"], round(7 * 3600 / 3))
        self.assertEqual(h["streak"], 2)   # 8th and 9th; today not started yet

    def test_streak_and_average_only_with_enough_data(self):
        add(self.db, date(2024, 5, 10), 10, 11)
        h = stats.build_history(self.db, date(2024, 5, 10))
        self.assertIsNone(h["average_seconds"])
        self.assertIsNone(h["streak"])

    def test_history_splits_midnight_sessions(self):
        i = self.db.start_session("A", ts(2024, 5, 1, 23, 0))
        self.db.set_end(i, ts(2024, 5, 2, 1, 0))
        h = stats.build_history(self.db, date(2024, 5, 2))
        d = {x["date"]: x["total"] for x in h["days"]}
        self.assertEqual(d["2024-05-01"], 3600)
        self.assertEqual(d["2024-05-02"], 3600)

    def test_week_marks_untracked(self):
        add(self.db, date(2024, 5, 10), 10, 11)
        week = stats.build_week(self.db, date(2024, 5, 10))
        self.assertFalse(week[0]["tracked"])
        self.assertTrue(week[-1]["tracked"])

    def test_demo_history_spans_weeks(self):
        import demo
        path, tmp = demo.make_demo_db()
        try:
            db = Database(path)
            h = stats.build_history(db, date.today())
            self.assertGreaterEqual(len(h["days"]), 40)
            self.assertGreaterEqual(h["tracked_days"], 25)
            self.assertTrue(any(not d["tracked"] for d in h["days"]))
            db.close()
        finally:
            demo.cleanup(tmp)


class AlreadyRunningTests(unittest.TestCase):
    def test_second_launch_opens_dashboard_and_starts_nothing(self):
        name = "Local\\CookedTest" + str(os.getpid())
        self.assertTrue(winapi.acquire_single_instance(name))   # the "running" tracker
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        db_path = os.path.join(tmp.name, "second.db")
        out = io.StringIO()
        with mock.patch("webbrowser.open") as opened, mock.patch("cooked.running_port", return_value=9123), \
                mock.patch("tracker.run_tracker") as run, redirect_stdout(out):
            code = cooked.main(["--db", db_path], mutex_name=name)
        self.assertEqual(code, 0)
        opened.assert_called_once_with("http://127.0.0.1:9123/")
        run.assert_not_called()
        self.assertFalse(os.path.exists(db_path))
        self.assertIn("already running", out.getvalue())


if __name__ == "__main__":
    unittest.main()
