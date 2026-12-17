import unittest
from tests.helpers import ts, temp_db
import config
import winapi
from toast import Streak
from tracker import Recorder


class RecorderTests(unittest.TestCase):
    def setUp(self):
        self.tmp, self.db = temp_db()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.db.close)
        self.rec = Recorder(self.db)

    def rows(self):
        return self.db.conn.execute("SELECT app, started, ended FROM sessions ORDER BY id").fetchall()

    def test_idle_wraparound(self):
        self.assertEqual(winapi.idle_ms(5000, 1000), 4000)
        self.assertEqual(winapi.idle_ms(100, 0xFFFFFF00), 356)

    def test_basic_and_switch(self):
        t = 1_000_000.0
        for i in range(10):
            self.rec.tick(t + i, "A", 0)
        for i in range(10, 20):
            self.rec.tick(t + i, "B", 0)
        self.rec.close()
        r = self.rows()
        self.assertEqual([x[0] for x in r], ["A", "B"])
        self.assertEqual(r[0][2], r[1][1])  # no gap on switch
        self.assertEqual(r[1][2] - r[0][1], 19)

    def test_idle_is_not_credited(self):
        t = ts(2024, 5, 1, 12)
        # user active until t+60, then no input at all
        for i in range(0, 300):
            idle = max(0, i - 60)
            self.rec.tick(t + i, "A", idle)
        self.rec.close()
        (app, s, e), = self.rows()
        self.assertAlmostEqual(e - s, 60, delta=1)  # last input at +60

    def test_short_idle_still_counts(self):
        t = ts(2024, 5, 1, 12)
        for i in range(100):
            self.rec.tick(t + i, "A", 50)
        self.rec.close()
        self.assertAlmostEqual(self.rows()[0][2] - self.rows()[0][1], 99, delta=1)

    def test_idle_video_counts_but_capped(self):
        t = ts(2024, 5, 1, 12)
        hours = 3 * 3600
        for i in range(0, hours, 5):
            self.rec.tick(t + i, "YouTube", i, is_video=True)  # never touched input
        self.rec.close()
        (app, s, e), = self.rows()
        self.assertAlmostEqual(e - s, config.VIDEO_IDLE_CAP, delta=10)

    def test_sleep_gap_not_credited(self):
        t = ts(2024, 5, 1, 12)
        for i in range(10):
            self.rec.tick(t + i, "A", 0)
        for i in range(8 * 3600, 8 * 3600 + 10):   # laptop slept 8 hours
            self.rec.tick(t + i, "A", 0)
        self.rec.close()
        r = self.rows()
        self.assertEqual(len(r), 2)
        self.assertLess(sum(x[2] - x[1] for x in r), 30)

    def test_lock_screen_not_counted(self):
        t = ts(2024, 5, 1, 12)
        for i in range(10):
            self.rec.tick(t + i, "A", 0)
        for i in range(10, 60):
            self.assertFalse(self.rec.tick(t + i, None, 0))
        self.rec.close()
        r = self.rows()
        self.assertAlmostEqual(r[0][2] - r[0][1], 9, delta=1)

    def test_midnight_split(self):
        t = ts(2024, 5, 1, 23, 59, 50)
        for i in range(30):
            self.rec.tick(t + i, "A", 0)
        self.rec.close()
        r = self.rows()
        self.assertEqual(len(r), 2)
        midnight = ts(2024, 5, 2)
        self.assertEqual(r[0][2], midnight)
        self.assertEqual(r[1][1], midnight)

    def test_periodic_flush(self):
        t = 2_000_000.0
        for i in range(25):
            self.rec.tick(t + i, "A", 0)
        # not closed (crash): the database already has a recent end time
        self.assertGreaterEqual(self.rows()[0][2], t + 20 - 1)


class StreakTests(unittest.TestCase):
    def test_fires_after_threshold_with_cooldown(self):
        s = Streak(threshold=100, cooldown=500, grace=10)
        fired = [t for t in range(0, 700) if s.update(t, True)]
        self.assertEqual(fired, [100, 600])

    def test_break_resets(self):
        s = Streak(threshold=100, cooldown=500, grace=10)
        for t in range(0, 90):
            s.update(t, True)
        for t in range(90, 120):
            s.update(t, False)   # long break
        fired = [t for t in range(120, 300) if s.update(t, True)]
        self.assertEqual(fired, [220])   # a fresh 100 s streak from t=120


if __name__ == "__main__":
    unittest.main()
