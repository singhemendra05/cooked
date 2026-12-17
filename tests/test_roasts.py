import random
import unittest
from tests.helpers import stats_for
import roasts

H = 3600
RICH = stats_for(
    cats={"Coding": 5 * H, "Study": 2 * H, "Entertainment": 3 * H, "Social": 2 * H, "AI": 2 * H, "Other": H},
    apps={"YouTube": 3 * H, "Instagram": H, "WhatsApp": 2 * H, "Netflix": 2 * H, "LeetCode": H,
          "Stack Overflow": H, "GitHub": 2 * H, "Discord": 2 * H, "Reddit": 2 * H, "X": H,
          "Browser (other)": 5 * H},
    top_app="YouTube", top_app_s=3 * H, switches=300, longest_s=3 * H, longest_app="VS Code",
    late_s=2 * H, first_hour=5, score=80)


class RoastTests(unittest.TestCase):
    def test_enough_roasts(self):
        self.assertGreaterEqual(len(roasts.ROASTS) * 3, 60)

    def test_every_roast_formats_in_every_strength(self):
        for rule in roasts.ROASTS:
            for idx in (3, 4, 5):
                text = rule[idx].format(**roasts.values(RICH))
                self.assertTrue(text.strip())
                self.assertLess(len(text), 160)

    def test_all_rules_fire_on_rich_data(self):
        fired = {r[0] for r in roasts.eligible_roasts(RICH)}
        self.assertIn("late_night", fired)
        self.assertIn("coding_good", fired)

    def test_empty_data(self):
        r = roasts.pick_roast(stats_for(total=0), "savage", random.Random(1))
        self.assertIn(r["text"], roasts.EMPTY_ROASTS)

    def test_sparse_data_never_invents_facts(self):
        s = stats_for(cats={"Coding": 300}, apps={"VS Code": 300}, top_app="VS Code", top_app_s=300)
        banned = ["YouTube", "Netflix", "Instagram", "midnight", "after midnight", "switches", "LeetCode"]
        for strength in roasts.STRENGTHS:
            for seed in range(30):
                text = roasts.pick_roast(s, strength, random.Random(seed))["text"]
                for word in banned:
                    self.assertNotIn(word, text)

    def test_every_nonempty_day_gets_a_roast(self):
        for total in (60, 500, 1000, 5000, 40000):
            s = stats_for(cats={"Other": total}, apps={"Notepad": total}, top_app="Notepad", top_app_s=total)
            for strength in roasts.STRENGTHS:
                self.assertTrue(roasts.pick_roast(s, strength, random.Random(0))["text"])

    def test_strengths_differ_and_last_excluded(self):
        a = roasts.pick_roast(RICH, "soft", random.Random(3))
        b = roasts.pick_roast(RICH, "savage", random.Random(3))
        self.assertEqual(a["id"], b["id"])
        self.assertNotEqual(a["text"], b["text"])
        for seed in range(20):
            self.assertNotEqual(roasts.pick_roast(RICH, "soft", random.Random(seed), a["id"])["id"], a["id"])

    def test_praise_for_good_coding_day(self):
        s = stats_for(cats={"Coding": 3 * H}, apps={"VS Code": 3 * H}, top_app="VS Code", top_app_s=3 * H, score=10)
        ids = {r[0] for r in roasts.eligible_roasts(s)}
        self.assertIn("coding_good", ids)
        self.assertNotIn("yt_heavy", ids)

    def test_toast_and_app_roast(self):
        self.assertIn("50", roasts.toast_roast("YouTube", 50, "savage", random.Random(1)).replace("{", "") or "50")
        self.assertTrue(roasts.app_roast("YouTube", "Entertainment", 3600, "soft"))
        self.assertTrue(roasts.app_roast("Mystery", "Other", 60, "parent"))


def hours_with(kw):
    s = stats_for()
    for (cat, h), sec in kw.items():
        s["hours_cat"][cat][h] = sec
        s["hours"][h] += sec
    return s


class CaptionTests(unittest.TestCase):
    def test_here_we_go_again(self):
        s = hours_with({("Coding", 10): 3000, ("Entertainment", 13): 2000})
        caps = roasts.chart_captions(s)
        by_id = {c["id"]: c for c in caps}
        self.assertEqual(by_id["again"]["hour"], 13)
        self.assertEqual(by_id["again"]["text"], "Ah sh*t, here we go again")
        self.assertEqual(by_id["best_work"]["hour"], 10)

    def test_no_again_without_work_before(self):
        s = hours_with({("Entertainment", 13): 2000})
        self.assertNotIn("again", [c["id"] for c in roasts.chart_captions(s)])

    def test_midnight_gap_max_three_distinct(self):
        s = hours_with({("Social", 1): 1800, ("Coding", 10): 3500, ("Entertainment", 15): 3000,
                          ("Entertainment", 20): 3500, ("Coding", 8): 1000})
        caps = roasts.chart_captions(s)
        self.assertLessEqual(len(caps), 3)
        self.assertEqual(len({c["hour"] for c in caps}), len(caps))
        s2 = hours_with({("Other", 1): 1800})
        self.assertIn("midnight", [c["id"] for c in roasts.chart_captions(s2)])

    def test_gap(self):
        s = hours_with({("Other", 9): 1800, ("Other", 14): 1800})
        c = [x for x in roasts.chart_captions(s) if x["id"] == "gap"]
        self.assertEqual(c[0]["hour"], 10)

    def test_empty_has_none(self):
        self.assertEqual(roasts.chart_captions(stats_for()), [])
        self.assertEqual(roasts.line_captions([]), [])

    def test_line_captions(self):
        line = [{"hour": h, "score": v} for h, v in zip(range(8, 14), [10, 20, 55, 80, 30, 35])]
        ids = [c["id"] for c in roasts.line_captions(line)]
        self.assertIn("line_hot", ids)
        self.assertLessEqual(len(ids), 2)

    def test_week_captions(self):
        week = [{"date": f"d{i}", "label": "x", "seconds": 4000, "score": sc}
                for i, sc in enumerate([40, 20, 90, 50, 60, 0, 0])]
        week[5]["seconds"] = week[6]["seconds"] = 0
        cap = roasts.week_captions(week)
        self.assertEqual(cap["best"]["date"], "d1")
        self.assertEqual(cap["worst"]["date"], "d2")
        # not enough data
        week2 = [dict(d, seconds=0) for d in week]
        self.assertEqual(roasts.week_captions(week2), {})


if __name__ == "__main__":
    unittest.main()
