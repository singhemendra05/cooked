import unittest
from datetime import date
from tests.helpers import ts, temp_db
import stats


class StatsTests(unittest.TestCase):
    def test_midnight_hour_split(self):
        # 23:30 -> 00:30 next day, attributed 30m + 30m
        rows = [("A", ts(2024, 5, 1, 23, 30), ts(2024, 5, 2, 0, 30))]
        d1, d2 = date(2024, 5, 1), date(2024, 5, 2)
        for d, hour in ((d1, 23), (d2, 0)):
            lo, hi = stats.day_bounds(d)
            h = stats.hour_buckets(stats.clip(rows, lo, hi), d)
            self.assertAlmostEqual(h[hour], 1800)
            self.assertAlmostEqual(sum(h), 1800)

    def test_session_across_hours(self):
        d = date(2024, 5, 1)
        h = stats.hour_buckets([("A", ts(2024, 5, 1, 9, 45), ts(2024, 5, 1, 11, 15))], d)
        self.assertEqual([round(x) for x in h[9:12]], [900, 3600, 900])

    def test_switches_and_focus(self):
        rows = [("A", 0, 100), ("A", 102, 200), ("B", 200, 300), ("A", 1000, 1100)]
        self.assertEqual(stats.count_switches(rows), 1)  # last A follows an idle gap
        m = stats.merge_stretches(rows)
        self.assertEqual(m[0], ["A", 0, 200])

    def test_cooked_score(self):
        self.assertEqual(stats.cooked_score(0, 0, 0), 0)
        self.assertEqual(stats.cooked_score(7200, 0, 7200), 100)
        self.assertLess(stats.cooked_score(0, 7200, 7200), 25)
        # little data stays near the baseline
        self.assertLessEqual(stats.cooked_score(300, 0, 300), 30)
        self.assertGreater(stats.cooked_score(3600, 3600, 7200), stats.cooked_score(0, 7200, 7200))

    def test_stages(self):
        self.assertEqual(stats.stage_of(0), "Locked in")
        self.assertEqual(stats.stage_of(30), "Lightly toasted")
        self.assertEqual(stats.stage_of(60), "Cooked")
        self.assertEqual(stats.stage_of(100), "Burnt")

    def test_build_day_and_empty(self):
        tmp, db = temp_db()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(db.close)
        empty = stats.build_day(db, date(2024, 5, 1))
        self.assertEqual(empty["total"], 0)
        self.assertEqual(empty["line"], [])
        i = db.start_session("VS Code", ts(2024, 5, 1, 10)); db.set_end(i, ts(2024, 5, 1, 12))
        i = db.start_session("YouTube", ts(2024, 5, 1, 12)); db.set_end(i, ts(2024, 5, 1, 13))
        s = stats.build_day(db, date(2024, 5, 1))
        self.assertEqual(round(s["total"]), 10800)
        self.assertEqual(s["switches"], 1)
        self.assertEqual(s["top_app"], "VS Code")
        self.assertEqual(round(s["cats"]["Coding"]), 7200)
        self.assertEqual(len(s["line"]), 3)  # hours 10, 11, 12


if __name__ == "__main__":
    unittest.main()
