# Cooked

iOS-style Screen Time for a Windows laptop that roasts you for it.
It tracks which app (and which website) is in front of you, shows a dashboard
in your browser and tells you, Gen Z style, how cooked you are today.

Pure Python standard library plus plain HTML/CSS/JS. No pip installs, no CDN,
no network requests.

## Run

```
python cooked.py
```

This starts the tracker and the dashboard (http://127.0.0.1:8765) and opens your browser.
Or double-click `run_cooked.bat`.

Other options:

| Command | What it does |
|---|---|
| `python cooked.py --demo` | Fake data in a temporary database, clearly marked DEMO, nothing is tracked |
| `python cooked.py --no-browser` | Do not open the browser |
| `python cooked.py --no-popups` | Never show pop-ups |
| `python cooked.py --db some.db` | Use another database file |
| `python cooked.py --test-toast` | Show one test pop-up |
| `python -m unittest discover -s tests -t .` | Run the tests |

Stop with Ctrl+C, or the "Stop Cooked" button on the dashboard.

### Start with Windows (opt-in)

```
powershell -ExecutionPolicy Bypass -File scripts\enable_autostart.ps1
powershell -ExecutionPolicy Bypass -File scripts\disable_autostart.ps1
```

Enabling adds a shortcut to your Startup folder that runs `pythonw` silently in the background (no console window, and no browser tab at login). Open the dashboard any time with `run_cooked.bat` or `python cooked.py`.
Nothing is enabled automatically. Messages go to `%LOCALAPPDATA%\Cooked\cooked.log`.

## Everyday record

- Every day is kept forever (no automatic deletion) in the SQLite database, so it survives restarts and reboots. Restarting on the same day just keeps adding to that day's total.
- The dashboard refreshes every 15 s and instantly when you come back to the tab, including the session in progress. A tab left open overnight rolls over to the new day at midnight.
- **History** (button in the header) lists every day from your first recorded one: total, cooked level, top app and title. Days when Cooked was not running show **not tracked**, never 0h. Daily average and streak appear only once there are at least 2 tracked days.
- Running `python cooked.py` while Cooked is already running in the background just opens the existing dashboard (no second tracker).

## How it works

- `winapi.py` asks Windows once a second for the foreground window (ctypes) and for the last input time.
- `tracker.py` turns that into sessions (app, start, end) saved in SQLite. The open session is saved every 2 s, so the dashboard is always current and a crash loses at most a couple of seconds.
- `detect.py` guesses the site from a browser title (YouTube, GitHub, ...).
- `stats.py` computes totals, hours, switches, the cooked score.
- `roasts.py` holds every joke. `server.py` serves the JSON API; `web/` is the dashboard.

Tracking rules:

- **Idle**: no keyboard/mouse for 2 minutes stops counting, and those idle minutes are taken back. Idle time less than 2 minutes still counts.
- **Video exception**: YouTube, Netflix, Prime Video, Hotstar, Twitch and players like VLC keep counting while idle, but only for 30 minutes of idle (`VIDEO_IDLE_CAP` in `config.py`), so a forgotten tab does not count all night.
- **Lock screen** is not counted. **Sleep / clock jumps** over 10 s are not credited.
- Sessions are split at midnight; the hour graph is attributed by hour.
- **App switch** = moving directly from one app to a different one (not after an idle break).
- Only one tracker can run at a time (named Windows mutex).

### Cooked level (0-100%)

```
raw = 15 + 100 * (entertainment+social share) - 40 * (coding+study share)   # clamped 0..100
```

With under 30 minutes of data the score is blended toward 15 so a few minutes cannot show 100%.
Stages: 0-24 Locked in, 25-49 Lightly toasted, 50-74 Cooked, 75-100 Burnt.
AI and Other are neutral. The "through the day" graph is this same score, cumulative up to each hour.

### Graph captions

Short meme captions are attached to real data points: the first return to entertainment/social after a
coding/study stretch ("Ah sh*t, here we go again"), peak entertainment hour, best work hour,
activity after midnight, a gap of quiet hours, cooked-level milestones, and best/worst day of the week
(only with 3+ days of data). They are plain text rules in `roasts.py` (`CAPTIONS` and `chart_captions()`).

## Privacy

- Everything stays on your laptop. The server listens on 127.0.0.1 only and checks the Host header; POST requests also need a same-origin Origin header.
- Window titles are only used in memory to pick a name from a list. **Raw titles are never stored or logged**, only names such as "YouTube" or "VS Code" and timestamps.
- The database lives in `%LOCALAPPDATA%\Cooked\cooked.db` (not in this folder, because OneDrive can corrupt a live database). Delete that folder to erase all data.

## Customising

- **Categories, site names, idle limits**: `config.py`. Move an app between lists in `CATEGORIES`, add a site to `SITE_RULES`.
- **Roasts**: `roasts.py`. Each rule is `(id, weight, condition, soft_text, savage_text, parent_text)`. Add a tuple to `ROASTS`; it only shows when its condition is true. Placeholders like `{youtube}` come from `values()`.
- Pop-up timing: `TOAST_AFTER`, `TOAST_COOLDOWN` in `config.py` (default 45 min, 60 min cooldown). Toggle in the dashboard.
- Roasts only target habits. Keep it that way.

## Limitations

- Site detection is a guess from the tab title. Only the active tab is visible, titles can be changed by pages, and unknown sites show as "Browser (other)". Private/incognito windows work the same way.
- Games and apps you have not named appear under the process name and category "Other".
- Windows only. Elevated (admin) windows may show as "Unknown".
- The pop-up is a small always-on-top window; it does not take focus but cannot be perfect on every setup.
- The receipt and graphs need a modern browser (Edge/Chrome/Firefox).
