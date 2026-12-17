"""All the jokes live in this file. Edit freely.

ROASTS      - main roasts. Each rule only fires when the data supports it.
APP_ROASTS  - one-liners next to each app in the list.
TOAST       - pop-up lines after 45 minutes of fun apps.
CAPTIONS    - meme captions on the graphs (see the chart_captions() rules).

Text uses {placeholders}, filled from values() below. Roast habits only.
"""
import random

from util import fmt_dur

STRENGTHS = {"soft": "Soft", "savage": "Savage", "parent": "Asian Parent"}
DEFAULT_STRENGTH = "savage"

H = 3600


def _a(s, name):
    return s["apps"].get(name, 0)


def _c(s, name):
    return s["cats"].get(name, 0)


# (id, weight, condition(stats) -> bool, soft, savage, parent)
# weight 1 = generic filler, 3 = specific and more fun.
ROASTS = [
    ("sparse", 1, lambda s: 60 <= s["total"] < 900,
     "Only {total} tracked so far. A very gentle start.",
     "{total} of data. I have seen loading screens with more commitment.",
     "Only {total}? Good. Now use the rest of the day for studying."),
    ("short_day", 1, lambda s: 900 <= s["total"] < 3600,
     "Only {total} today. Light and breezy.",
     "{total} total. Is this a screen time speedrun?",
     "Only {total} on the laptop. Good. Now open the textbook."),
    ("top_app", 1, lambda s: s["total"] >= 900 and s["top_app_s"] >= 600,
     "{top_app} led the day with {top_time}. No judgment. Slight judgment.",
     "{top_app} got {top_time} of you today. It did not even buy you dinner.",
     "{top_time} on {top_app}. Did {top_app} pay your fees?"),
    ("yt_over_coding", 3, lambda s: _a(s, "YouTube") >= 1800 and _a(s, "YouTube") > _c(s, "Coding"),
     "YouTube beat coding today: {youtube} to {coding}. Tomorrow is a rematch.",
     "{youtube} of YouTube versus {coding} of coding. The algorithm is your real manager.",
     "{youtube} on YouTube, {coding} of coding. Which one is giving you a job?"),
    ("yt_heavy", 3, lambda s: _a(s, "YouTube") >= 2 * H,
     "{youtube} of YouTube. At least the video quality was good.",
     "{youtube} on YouTube. That is a part-time job with no salary.",
     "{youtube} watching videos! Even the lecture would have been shorter."),
    ("late_night", 3, lambda s: s["late_s"] >= 1800,
     "{late} of screen time between midnight and 5 AM. Sleep is free, you know.",
     "{late} on the screen after midnight. Nothing good happens here except bugs.",
     "Awake after midnight for {late}? Sleep is also part of studying."),
    ("switches_high", 3, lambda s: s["switches"] >= 150,
     "{switches} app switches. Your attention is doing parkour.",
     "{switches} app switches. Your focus has more tabs open than your brain has RAM.",
     "{switches} switches! Pick one thing and finish it."),
    ("short_focus", 3, lambda s: s["total"] >= H and s["longest_s"] < 900,
     "Your longest single stretch was {longest}. Short, but honest.",
     "Longest focus: {longest}. A goldfish says hi.",
     "Longest focus only {longest}. In exams you get three hours."),
    ("coding_good", 3, lambda s: _c(s, "Coding") >= 2 * H,
     "{coding} of coding today. That is genuinely good. Drink some water.",
     "{coding} of coding. Okay fine, you can have this one. Do not let it go to your head.",
     "{coding} of coding. Acceptable. Now do some DSA."),
    ("locked_in", 3, lambda s: s["good"] >= 4 * H and s["score"] < 25,
     "{good} of coding and studying. You are locked in. Truly.",
     "{good} on coding and study. Who are you and what did you do with the real you?",
     "{good} of work. Finally, something to tell the relatives."),
    ("study_good", 3, lambda s: _c(s, "Study") >= H,
     "{study} of study time. Quietly impressive.",
     "{study} studying. Suspicious, but I will allow it.",
     "{study} of study. Good. Tomorrow, double it."),
    ("social_heavy", 3, lambda s: _c(s, "Social") >= 1.5 * H,
     "{social} on social apps. Your thumbs earned a rest.",
     "{social} of social media. Your thumbs have a higher step count than you.",
     "{social} on social media. Do the likes pay the rent?"),
    ("instagram", 3, lambda s: _a(s, "Instagram") >= 1800,
     "{instagram} of Instagram. Reels have excellent marketing.",
     "{instagram} on Instagram. Everyone's holiday looks better than your afternoon.",
     "{instagram} on Instagram. Those people are not studying for you."),
    ("ai_heavy", 3, lambda s: _c(s, "AI") >= 1.5 * H,
     "{ai} with AI chatbots. Hope some of it stayed in your head.",
     "{ai} chatting with AI. Your rubber duck now has a premium subscription.",
     "{ai} asking the computer. Did you learn it, or only copy it?"),
    ("ai_over_coding", 3, lambda s: _c(s, "AI") >= H and _c(s, "AI") > _c(s, "Coding"),
     "More time with AI ({ai}) than in your editor ({coding}). Interesting ratio.",
     "{ai} prompting, {coding} coding. Management material.",
     "{ai} asking AI, {coding} actually coding. Who is doing the homework?"),
    ("leetcode", 3, lambda s: _a(s, "LeetCode") >= 1800,
     "{leetcode} of LeetCode. Future interviews will thank you.",
     "{leetcode} on LeetCode. Impressive, until the Hard problem arrives.",
     "{leetcode} of LeetCode. Good. Now do one more."),
    ("stackoverflow", 3, lambda s: _a(s, "Stack Overflow") >= 1800,
     "{stackoverflow} on Stack Overflow. Research is a skill.",
     "{stackoverflow} on Stack Overflow. Copying carefully is still copying.",
     "{stackoverflow} on Stack Overflow. Did you also read the answers?"),
    ("whatsapp", 3, lambda s: _a(s, "WhatsApp") >= H,
     "{whatsapp} on WhatsApp. Busy social life.",
     "{whatsapp} on WhatsApp. Is the group chat a full-time job?",
     "{whatsapp} on WhatsApp. Who needs this much talking?"),
    ("netflix", 3, lambda s: _a(s, "Netflix") >= H,
     "{netflix} of Netflix. Cozy.",
     "{netflix} of Netflix. Still on 'one more episode', I assume.",
     "{netflix} of Netflix. Is Netflix on the syllabus?"),
    ("marathon", 3, lambda s: s["longest_s"] >= 2 * H,
     "{longest} straight in {longest_app}. Respect, but stretch.",
     "{longest} non-stop in {longest_app}. Do you even blink?",
     "{longest} in {longest_app} without a break. Good focus. Drink water."),
    ("tab_hoarder", 3, lambda s: _a(s, "Browser (other)") >= 1800 and _a(s, "Browser (other)") >= 0.4 * s["total"],
     "{browser_other} of unidentified browsing. A mystery tab adventure.",
     "{browser_other} in unnamed browser tabs. Even I cannot tell what you were doing.",
     "{browser_other} in the browser. What exactly were you researching?"),
    ("balanced", 3, lambda s: s["total"] >= H and s["bad"] < 0.2 * s["total"] and _c(s, "Coding") >= 1800,
     "Mostly work, little scrolling. A healthy day.",
     "Low scroll time today. Is this a glitch?",
     "Good balance today. Do not get used to praise."),
    ("long_day", 3, lambda s: s["total"] >= 10 * H,
     "{total} on screen today. Your eyes deserve a break.",
     "{total} of screen time. The sun is still out there, apparently.",
     "{total} on the laptop. Go outside for five minutes."),
    ("fun_dominant", 3, lambda s: s["bad"] >= 2 * H and s["bad"] > 2 * s["good"],
     "{bad} of fun apps versus {good} of work. Balance tomorrow?",
     "{bad} of entertainment and social versus {good} of work. The scoreboard is not close.",
     "{bad} of fun, {good} of work. Where is the balance?"),
    ("github", 3, lambda s: _a(s, "GitHub") >= H,
     "{github} on GitHub. Real project energy.",
     "{github} on GitHub. Commit more, scroll less.",
     "{github} on GitHub. Make sure something was pushed."),
    ("early_start", 3, lambda s: s["first_hour"] is not None and 4 <= s["first_hour"] <= 6 and s["total"] >= H,
     "First activity at {first_time}. Early bird energy.",
     "Active at {first_time}. Either very disciplined or never slept.",
     "Awake at {first_time}. Good. Study before the world wakes up."),
    ("discord", 3, lambda s: _a(s, "Discord") >= H,
     "{discord} on Discord. Community building.",
     "{discord} on Discord. Touch grass, then come back.",
     "{discord} on Discord. Are those people helping with homework?"),
    ("reddit", 3, lambda s: _a(s, "Reddit") >= H,
     "{reddit} on Reddit. Knowledge, mostly.",
     "{reddit} on Reddit. One more thread, famous last words.",
     "{reddit} on Reddit. Strangers' opinions will not pass exams."),
    ("x_site", 3, lambda s: _a(s, "X") >= 1800,
     "{x} on X. The timeline never ends.",
     "{x} on X. Reading the timeline is not a hobby.",
     "{x} on X. Does this help with exams?"),
    ("burnt", 3, lambda s: s["total"] >= 1800 and s["score"] >= 75,
     "Cooked level {score}%. Slightly overdone.",
     "{score}% cooked. The smoke alarm is going off.",
     "{score}% cooked. We need to talk."),
]

EMPTY_ROASTS = (
    "Nothing tracked yet. Even the roast has nothing to say.",
    "Zero data. Suspiciously innocent.",
    "No screen time recorded. Did you touch grass or just forget to open Cooked?",
)

# Per-app one-liners: app -> (soft, savage, parent). {time} is filled in.
APP_ROASTS = {
    "YouTube": ("{time}. Just one more video.", "{time}. The algorithm sends its regards.", "{time}. Is this a lecture?"),
    "Instagram": ("{time}. So many reels.", "{time}. Scrolling, not living.", "{time}. Those people have jobs."),
    "ChatGPT": ("{time}. A good study buddy.", "{time}. Ask it to do the thinking too?", "{time}. Did you learn or copy?"),
    "WhatsApp": ("{time}. Staying in touch.", "{time}. The group chat owns you.", "{time}. Who is talking so much?"),
    "Netflix": ("{time}. Cozy time.", "{time}. Are you still watching? Yes.", "{time}. Not on the syllabus."),
    "LeetCode": ("{time}. Nice grinding.", "{time}. Easy for the brave, hard for the rest.", "{time}. Good. More."),
    "Stack Overflow": ("{time}. Research time.", "{time}. Ctrl+C is not a skill.", "{time}. Did you read it?"),
    "Spotify": ("{time}. Good soundtrack.", "{time}. The playlist is doing more work than you.", "{time}. Study music, hopefully."),
    "Browser (other)": ("{time}. Various tabs.", "{time}. Mystery tabs, mystery results.", "{time}. What were you browsing?"),
}
# Fallback by category: (soft, savage, parent)
CATEGORY_ROASTS = {
    "Coding": ("{time}. Productive.", "{time}. Okay, builder.", "{time}. Acceptable."),
    "Study": ("{time}. Nice focus.", "{time}. Suspiciously studious.", "{time}. Good. More."),
    "Entertainment": ("{time}. Fun is allowed.", "{time}. Just one more, right?", "{time}. Not studying."),
    "Social": ("{time}. Keeping up.", "{time}. The feed thanks you.", "{time}. Who is this for?"),
    "AI": ("{time}. Helpful chats.", "{time}. Prompting hard.", "{time}. Think on your own too."),
    "Other": ("{time}.", "{time}. Unclear, but noted.", "{time}. What was this?"),
}

# Pop-up lines. {minutes} and {app} are real values from the streak.
TOAST = (
    ("{minutes} minutes of fun apps in a row. Gentle reminder: water, stretch, tasks.",
     "{minutes} minutes straight on fun apps, latest {app}. Your to-do list is watching.",
     "{minutes} minutes of fun apps in a row. Have you finished your work?"),
    ("A {minutes}-minute scroll streak. Maybe a short break?",
     "{minutes} minutes of {app}. Your assignments saw that.",
     "{minutes} minutes on {app}. Go study now."),
    ("You have been at it for {minutes} minutes. Time to switch things up?",
     "{minutes} minutes in. This is a speedrun to nowhere.",
     "{minutes} minutes! Close it and open a book."),
)

# Meme captions on graphs. {hour} is filled with e.g. "3 PM".
# They are only shown when the matching rule in chart_captions() fires.
CAPTIONS = {
    "again": "Ah sh*t, here we go again",
    "peak_fun": "bro got cooked here",
    "best_work": "main character arc",
    "midnight": "sleep left the chat",
    "gap": "touched grass (allegedly)",
    "line_hot": "ok now it is getting spicy",
    "line_back": "redemption arc loading",
    "line_burnt": "smoke alarm has entered the chat",
    "week_best": "wait, who is this? respect",
    "week_worst": "we do not speak about this day",
}


def values(s):
    d = fmt_dur
    h = s["first_hour"]
    first_time = "" if h is None else f"{(h % 12) or 12} {'AM' if h < 12 else 'PM'}"
    return {
        "total": d(s["total"]), "top_app": s["top_app"], "top_time": d(s["top_app_s"]),
        "switches": s["switches"], "late": d(s["late_s"]), "longest": d(s["longest_s"]),
        "longest_app": s["longest_app"], "youtube": d(_a(s, "YouTube")),
        "coding": d(_c(s, "Coding")), "study": d(_c(s, "Study")),
        "social": d(_c(s, "Social")), "ai": d(_c(s, "AI")),
        "good": d(s["good"]), "bad": d(s["bad"]), "score": s["score"],
        "instagram": d(_a(s, "Instagram")), "leetcode": d(_a(s, "LeetCode")),
        "stackoverflow": d(_a(s, "Stack Overflow")), "whatsapp": d(_a(s, "WhatsApp")),
        "netflix": d(_a(s, "Netflix")), "github": d(_a(s, "GitHub")),
        "discord": d(_a(s, "Discord")), "reddit": d(_a(s, "Reddit")),
        "x": d(_a(s, "X")), "browser_other": d(_a(s, "Browser (other)")),
        "first_time": first_time,
    }


def _idx(strength):
    return {"soft": 3, "savage": 4, "parent": 5}[strength if strength in STRENGTHS else DEFAULT_STRENGTH]


def eligible_roasts(s):
    return [r for r in ROASTS if r[2](s)]


def pick_roast(s, strength, rng=None, last_id=None):
    """Return {"id", "text"} for this day's stats."""
    rng = rng or random.Random()
    if s["total"] < 60:
        i = rng.randrange(len(EMPTY_ROASTS))
        return {"id": f"empty{i}", "text": EMPTY_ROASTS[i]}
    pool = eligible_roasts(s)
    if len(pool) > 1 and last_id:
        pool = [r for r in pool if r[0] != last_id] or pool
    # Specific rules (weight 3) are picked more often than generic ones.
    rule = rng.choices(pool, weights=[r[1] for r in pool])[0]
    return {"id": rule[0], "text": rule[_idx(strength)].format(**values(s))}


def app_roast(app, category, seconds, strength):
    pair = APP_ROASTS.get(app) or CATEGORY_ROASTS.get(category) or CATEGORY_ROASTS["Other"]
    return pair[_idx(strength) - 3].format(time=fmt_dur(seconds))


def toast_roast(app, minutes, strength, rng=None):
    rng = rng or random.Random()
    line = rng.choice(TOAST)[_idx(strength) - 3]
    return line.format(app=app, minutes=int(minutes))


def hour_label(h):
    return f"{(h % 12) or 12} {'AM' if h < 12 else 'PM'}"


def chart_captions(s, max_items=3):
    """Pick up to 3 captions for the hourly graph, each anchored to a real
    hour. Hours are distinct, so the markers never overlap."""
    hc, tot = s["hours_cat"], s["hours"]
    good = [hc["Coding"][h] + hc["Study"][h] for h in range(24)]
    bad = [hc["Entertainment"][h] + hc["Social"][h] for h in range(24)]
    found = []  # (key, hour), most important first

    # 1. First return to fun apps after a real stretch of coding/study.
    for i in range(24):
        if good[i] >= 900:
            for j in range(i + 1, 24):
                if bad[j] >= 600 and bad[j] > good[j]:
                    found.append(("again", j))
                    break
            break
    # 2. Hour with the most entertainment/social.
    if max(bad) >= 1200:
        found.append(("peak_fun", bad.index(max(bad))))
    # 3. Best coding/study hour.
    if max(good) >= 1800:
        found.append(("best_work", good.index(max(good))))
    # 4. Screen time after midnight.
    if max(tot[0:5]) >= 900:
        found.append(("midnight", tot.index(max(tot[0:5]))))
    # 5. A gap of 2+ quiet hours between two active hours.
    active = [h for h in range(24) if tot[h] >= 300]
    for a, b in zip(active, active[1:]):
        if b - a >= 3:
            found.append(("gap", a + 1))
            break

    out, used = [], set()
    for key, hour in found:
        if hour in used:
            continue
        used.add(hour)
        out.append({"id": key, "hour": hour, "label": hour_label(hour), "text": CAPTIONS[key]})
        if len(out) == max_items:
            break
    return sorted(out, key=lambda c: c["hour"])


def line_captions(line, max_items=2):
    """Captions for the cooked-level-through-the-day graph."""
    out, used = [], set()
    if len(line) < 3:
        return out
    crossed = None
    for p in line:
        if p["score"] >= 50:
            crossed = p
            break
    if crossed and crossed["hour"] != line[0]["hour"]:
        out.append({"id": "line_hot", "hour": crossed["hour"], "text": CAPTIONS["line_hot"]})
        used.add(crossed["hour"])
        # dropped back under 50 later?
        for p in line:
            if p["hour"] > crossed["hour"] and p["score"] < 40:
                out.append({"id": "line_back", "hour": p["hour"], "text": CAPTIONS["line_back"]})
                used.add(p["hour"])
                break
    peak = max(line, key=lambda p: p["score"])
    if peak["score"] >= 75 and peak["hour"] not in used and len(out) < max_items:
        out.append({"id": "line_burnt", "hour": peak["hour"], "text": CAPTIONS["line_burnt"]})
    for c in out:
        c["label"] = hour_label(c["hour"])
    return sorted(out, key=lambda c: c["hour"])[:max_items]


def week_captions(week):
    """Best/worst day of the 7, only with enough data (3+ days of 30+ min)."""
    real = [d for d in week if d["seconds"] >= 1800]
    if len(real) < 3:
        return {}
    best = min(real, key=lambda d: (d["score"], d["seconds"]))
    worst = max(real, key=lambda d: (d["score"], d["seconds"]))
    if worst["score"] - best["score"] < 10:
        return {}
    return {
        "best": {"date": best["date"], "text": CAPTIONS["week_best"]},
        "worst": {"date": worst["date"], "text": CAPTIONS["week_worst"]},
    }
