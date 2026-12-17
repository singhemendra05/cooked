"""Fake data for --demo. Written to a temporary database, never the real one."""
import os
import random
import shutil
import tempfile
from datetime import date, datetime, timedelta

from db import Database

WORK = [("VS Code", 5), ("GitHub", 1), ("Stack Overflow", 1), ("LeetCode", 1), ("Notion", 1), ("Terminal", 1)]
FUN = [("YouTube", 5), ("Instagram", 3), ("Netflix", 1), ("WhatsApp", 2), ("Browser (other)", 2),
       ("ChatGPT", 2), ("Spotify", 1), ("X", 1), ("Discord", 1)]

MOODS = ["grind", "doom", "balanced", "night", "doom", "balanced"]
DEMO_DAYS = 42   # six weeks of history


def _block(rng, db_rows, t, minutes, pool):
    """Fill `minutes` with short sessions of random apps from pool."""
    end = t + minutes * 60
    names, weights = zip(*pool)
    while t < end:
        app = rng.choices(names, weights)[0]
        length = rng.randint(2, 18) * 60
        e = min(end, t + length)
        db_rows.append((app, t, e))
        t = e + rng.randint(0, 3)   # tiny gap, like real switching
    return t


def make_day(rng, day, mood, now):
    rows = []
    midnight = datetime.combine(day, datetime.min.time()).timestamp()
    if day == now.date():
        t = now.timestamp() - 7.5 * 3600
    else:
        t = midnight + 9.5 * 3600
    if mood == "night":
        _block(rng, rows, midnight + 0.4 * 3600, 70, FUN)
    # Phase 1: a work stretch, then phase 2: "here we go again".
    work_min = {"grind": 240, "doom": 100, "balanced": 160, "night": 120}[mood]
    t = _block(rng, rows, t, work_min, WORK)
    t = _block(rng, rows, t, 25, WORK[:2])
    t += 20 * 60
    fun_min = {"grind": 60, "doom": 270, "balanced": 90, "night": 150}[mood]
    t = _block(rng, rows, t, fun_min, FUN)
    t += 90 * 60 if mood != "doom" else 10 * 60   # a break (or not)
    _block(rng, rows, t, 60, WORK if mood in ("grind", "balanced") else FUN)
    limit = now.timestamp()
    return [(a, s, min(e, limit)) for a, s, e in rows if s < limit]


def make_demo_db():
    """Returns (db_path, temp_dir). Delete temp_dir when finished."""
    tmp = tempfile.mkdtemp(prefix="cooked-demo-")
    path = os.path.join(tmp, "cooked-demo.db")
    rng = random.Random(42)
    now = datetime.now()
    db = Database(path)
    for i in range(DEMO_DAYS - 1, -1, -1):
        day = date.today() - timedelta(days=i)
        # A few older days were never tracked, so History shows "not tracked".
        if i >= 8 and rng.random() < 0.15:
            continue
        rows = make_day(rng, day, rng.choice(MOODS), now)
        db.conn.executemany("INSERT INTO sessions(app, started, ended) VALUES (?,?,?)", rows)
    db.conn.commit()
    db.close()
    return path, tmp


def cleanup(tmp):
    shutil.rmtree(tmp, ignore_errors=True)
