import os
import sys
import tempfile
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db import Database  # noqa: E402


def ts(y, mo, d, h=0, mi=0, s=0):
    return datetime(y, mo, d, h, mi, s).timestamp()


def temp_db():
    tmp = tempfile.TemporaryDirectory()
    return tmp, Database(os.path.join(tmp.name, "t.db"))


def stats_for(**over):
    """A plain stats dict (like stats.build_day returns) for roast tests."""
    cats = {c: 0.0 for c in ["Coding", "Study", "Entertainment", "Social", "AI", "Other"]}
    cats.update(over.pop("cats", {}))
    apps = over.pop("apps", {})
    total = over.pop("total", sum(cats.values()))
    s = {"day": "2026-01-01", "total": total, "apps": apps, "cats": cats,
         "hours": [0.0] * 24, "hours_cat": {c: [0.0] * 24 for c in cats},
         "top_app": "", "top_app_s": 0.0, "switches": 0, "longest_s": 0.0,
         "longest_app": "", "late_s": 0.0, "first_hour": None, "last_hour": None,
         "bad": cats["Entertainment"] + cats["Social"], "good": cats["Coding"] + cats["Study"],
         "score": 0, "stage": "Locked in", "title": "", "line": []}
    s.update(over)
    return s
