"""Turns raw sessions into the numbers the dashboard shows."""
from datetime import date, datetime, timedelta

import config

STAGES = [(25, "Locked in"), (50, "Lightly toasted"), (75, "Cooked"), (101, "Burnt")]
TRACKED_MIN = 60.0  # under this a day counts as 'not tracked'
MERGE_GAP = 5.0  # sessions closer than this (same app) are one stretch


def day_bounds(day):
    lo = datetime.combine(day, datetime.min.time())
    return lo.timestamp(), (lo + timedelta(days=1)).timestamp()


def clip(rows, lo, hi):
    """Cut sessions to [lo, hi); drop empty ones."""
    out = []
    for app, s, e in rows:
        s2, e2 = max(s, lo), min(e, hi)
        if e2 > s2:
            out.append((app, s2, e2))
    return out


def hour_buckets(sessions, day):
    """Seconds in each of the 24 local hours of `day`."""
    base = datetime.combine(day, datetime.min.time())
    edges = [(base + timedelta(hours=h)).timestamp() for h in range(25)]
    out = [0.0] * 24
    for _app, s, e in sessions:
        for h in range(24):
            overlap = min(e, edges[h + 1]) - max(s, edges[h])
            if overlap > 0:
                out[h] += overlap
    return out


def merge_stretches(sessions, gap=MERGE_GAP):
    """Join back-to-back rows of the same app into [app, start, end]."""
    merged = []
    for app, s, e in sorted(sessions, key=lambda r: r[1]):
        if merged and merged[-1][0] == app and s - merged[-1][2] <= gap:
            merged[-1][2] = max(merged[-1][2], e)
        else:
            merged.append([app, s, e])
    return merged


def count_switches(sessions, gap=MERGE_GAP):
    """An app switch = the next session is a different app and starts right
    after the previous one (not after an idle break)."""
    rows = sorted(sessions, key=lambda r: r[1])
    n = 0
    for prev, nxt in zip(rows, rows[1:]):
        if prev[0] != nxt[0] and nxt[1] - prev[2] <= gap:
            n += 1
    return n


def cooked_score(bad, good, total):
    """0-100. bad = entertainment+social seconds, good = coding+study seconds.

    raw = 15 + 100 * bad_share - 40 * good_share   (clamped to 0..100)
    With less than 30 minutes of data the score is blended toward the
    baseline of 15, so a few minutes of YouTube cannot show 100%.
    """
    if total <= 0:
        return 0
    raw = 15 + 100 * (bad / total) - 40 * (good / total)
    raw = max(0.0, min(100.0, raw))
    confidence = min(1.0, total / 1800.0)
    return round(confidence * raw + (1 - confidence) * 15)


def stage_of(score):
    for limit, name in STAGES:
        if score < limit:
            return name
    return STAGES[-1][1]


def daily_title(s):
    c, a = s["cats"], s["apps"]
    good = c["Coding"] + c["Study"]
    chat = sum(a.get(n, 0) for n in config.CHAT_APPS)
    if s["total"] < 600:
        return "Barely Here"
    if s["late_s"] >= 1800:
        return "3 AM Philosopher"
    if s["switches"] >= 250:
        return "Switch Goblin"
    if chat >= 3600:
        return "Certified Yapper"
    if a.get("Browser (other)", 0) >= 0.4 * s["total"] or len(a) >= 14:
        return "Tab Hoarder"
    if c["Social"] >= 5400:
        return "Professional Doomscroller"
    if c["Entertainment"] >= 10800:
        return "Binge Chef"
    if good >= 14400:
        return "Locked-in Legend"
    if c["Coding"] >= 7200:
        return "Compiler's Best Friend"
    if c["AI"] >= 5400:
        return "Prompt Whisperer"
    if c["Study"] >= 3600:
        return "Library Ghost"
    return "Lightly Seasoned"


def build_day(db, day):
    lo, hi = day_bounds(day)
    return build_day_from_rows(day, clip(db.sessions_between(lo, hi), lo, hi))


def build_day_from_rows(day, sessions):
    """sessions: (app, start, end) already clipped to `day`."""
    apps = {}
    cats = {name: 0.0 for name in config.CATEGORY_NAMES}
    by_cat_sessions = {name: [] for name in config.CATEGORY_NAMES}
    for app, s, e in sessions:
        apps[app] = apps.get(app, 0.0) + (e - s)
        cat = config.category_of(app)
        cats[cat] += e - s
        by_cat_sessions[cat].append((app, s, e))
    total = sum(cats.values())
    hours_cat = {cat: hour_buckets(rows, day) for cat, rows in by_cat_sessions.items()}
    hours = [sum(hours_cat[c][h] for c in hours_cat) for h in range(24)]
    stretches = merge_stretches(sessions)
    longest = max(stretches, key=lambda r: r[2] - r[1], default=None)
    top = max(apps.items(), key=lambda kv: kv[1], default=("", 0.0))
    active = [h for h in range(24) if hours[h] >= 60]
    bad = cats["Entertainment"] + cats["Social"]
    good = cats["Coding"] + cats["Study"]
    score = cooked_score(bad, good, total)
    s = {
        "day": day.isoformat(), "total": total, "apps": apps, "cats": cats,
        "hours": hours, "hours_cat": hours_cat,
        "top_app": top[0], "top_app_s": top[1],
        "switches": count_switches(sessions),
        "longest_s": (longest[2] - longest[1]) if longest else 0.0,
        "longest_app": longest[0] if longest else "",
        "late_s": sum(hours[0:5]),
        "first_hour": active[0] if active else None,
        "last_hour": active[-1] if active else None,
        "bad": bad, "good": good, "score": score, "stage": stage_of(score),
    }
    s["title"] = daily_title(s)
    s["line"] = cooked_line(s)
    return s


def cooked_line(s):
    """Cumulative cooked level at the end of each active hour."""
    if s["first_hour"] is None:
        return []
    out = []
    bad = good = total = 0.0
    for h in range(s["first_hour"], s["last_hour"] + 1):
        hc = s["hours_cat"]
        bad += hc["Entertainment"][h] + hc["Social"][h]
        good += hc["Coding"][h] + hc["Study"][h]
        total += s["hours"][h]
        out.append({"hour": h, "score": cooked_score(bad, good, total) if total else 0})
    return out


def build_week(db, day):
    """The 7 days ending at `day`, oldest first."""
    out = []
    for i in range(6, -1, -1):
        d = day - timedelta(days=i)
        st = build_day(db, d)
        out.append({"date": d.isoformat(), "label": d.strftime("%a"),
                    "seconds": round(st["total"]), "score": st["score"],
                    "tracked": st["total"] >= TRACKED_MIN})
    return out


def build_history(db, today):
    """Every day from the first recorded one up to `today`, newest first.
    Days with no (or under a minute of) tracking are marked tracked=False."""
    first = db.first_start()
    if first is None:
        return {"days": [], "tracked_days": 0, "average_seconds": None, "streak": None}
    first_day = date.fromtimestamp(first)
    lo, _ = day_bounds(first_day)
    _, hi = day_bounds(today)
    per_day = {}   # one pass over all rows, split at midnights
    for app, s, e in db.sessions_between(lo, hi):
        d = max(date.fromtimestamp(s), first_day)
        while True:
            dlo, dhi = day_bounds(d)
            if dlo >= e or d > today:
                break
            seg = clip([(app, s, e)], dlo, dhi)
            if seg:
                per_day.setdefault(d, []).extend(seg)
            d += timedelta(days=1)
    days = []
    d = first_day
    while d <= today:
        st = build_day_from_rows(d, per_day.get(d, []))
        tracked = st["total"] >= TRACKED_MIN
        days.append({"date": d.isoformat(), "tracked": tracked, "total": round(st["total"]),
                     "score": st["score"], "stage": st["stage"],
                     "top_app": st["top_app"], "title": st["title"] if tracked else ""})
        d += timedelta(days=1)
    days.reverse()
    tracked_list = [x for x in days if x["tracked"]]
    average = round(sum(x["total"] for x in tracked_list) / len(tracked_list)) if len(tracked_list) >= 2 else None
    # streak = consecutive tracked days ending today (or yesterday, if today has not started yet)
    streak = 0
    for i, x in enumerate(days):
        if x["tracked"]:
            streak += 1
        elif i == 0:
            continue
        else:
            break
    return {"days": days, "tracked_days": len(tracked_list), "average_seconds": average,
            "streak": streak if streak >= 2 else None}
