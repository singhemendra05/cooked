"""All the settings you might want to change live here.

Edit CATEGORIES to move an app into another category. Names must match
what the tracker shows in the dashboard (e.g. "YouTube", "VS Code").
"""
import os

# ---- Tracker timing (seconds) ----
TICK = 1.0               # how often we look at the foreground window
FLUSH_EVERY = 2.0        # how often the open session is saved (dashboard stays live; crash loses <= this)
IDLE_LIMIT = 120.0       # no keyboard/mouse for this long = idle, stop counting
VIDEO_IDLE_CAP = 30 * 60.0  # idle video/players still count, but only this long
GAP_LIMIT = 10.0         # a gap bigger than this between ticks = sleep, not credited

# ---- Pop-up toast ----
TOAST_AFTER = 45 * 60.0  # continuous entertainment/social before a toast
TOAST_COOLDOWN = 60 * 60.0
TOAST_GRACE = 120.0      # a short break (< this) does not reset the streak

# ---- Dashboard ----
HOST = "127.0.0.1"
PORT = 8765

# ---- Categories ----
CATEGORY_NAMES = ["Coding", "Study", "Entertainment", "Social", "AI", "Other"]

CATEGORIES = {
    "Coding": [
        "VS Code", "Visual Studio", "PyCharm", "IntelliJ IDEA", "Android Studio",
        "Terminal", "PowerShell", "Command Prompt", "Git Bash", "Notepad++",
        "Sublime Text", "GitHub", "LeetCode", "Stack Overflow", "Replit",
        "Codeforces", "HackerRank", "CodeChef", "Google Colab",
    ],
    "Study": [
        "Word", "PowerPoint", "Excel", "Notion", "Google Docs", "Wikipedia",
        "Coursera", "Khan Academy", "GeeksforGeeks", "W3Schools", "Obsidian",
        "Anki", "Google Classroom", "Acrobat", "PDF reader",
    ],
    "Entertainment": [
        "YouTube", "Netflix", "Spotify", "Prime Video", "Hotstar", "Twitch",
        "VLC", "Steam", "Epic Games", "Movies & TV", "Media Player",
    ],
    "Social": [
        "Instagram", "X", "Facebook", "Reddit", "WhatsApp", "Discord",
        "Telegram", "LinkedIn", "Snapchat", "Pinterest",
    ],
    "AI": ["ChatGPT", "Claude", "Gemini", "Perplexity", "Copilot"],
}
# Anything not listed above becomes "Other".

# Apps that count as "chatting" for the Certified Yapper title.
CHAT_APPS = ["WhatsApp", "Discord", "Telegram"]

# Idle time still counts for these (watching without touching the keyboard).
VIDEO_SITES = ["YouTube", "Netflix", "Prime Video", "Hotstar", "Twitch"]
VIDEO_PLAYERS = ["vlc", "mpv", "potplayermini64", "wmplayer", "video.ui"]

# ---- Process names -> display names (lowercase, without .exe) ----
BROWSERS = ["chrome", "msedge", "firefox", "brave", "opera", "vivaldi", "chromium", "arc"]

PROCESS_NAMES = {
    "code": "VS Code", "devenv": "Visual Studio", "pycharm64": "PyCharm",
    "idea64": "IntelliJ IDEA", "studio64": "Android Studio",
    "windowsterminal": "Terminal", "powershell": "PowerShell", "pwsh": "PowerShell",
    "cmd": "Command Prompt", "bash": "Git Bash", "notepad++": "Notepad++",
    "sublime_text": "Sublime Text", "explorer": "File Explorer", "notepad": "Notepad",
    "winword": "Word", "powerpnt": "PowerPoint", "excel": "Excel",
    "acrord32": "Acrobat", "acrobat": "Acrobat", "obsidian": "Obsidian", "anki": "Anki",
    "spotify": "Spotify", "vlc": "VLC", "steam": "Steam",
    "epicgameslauncher": "Epic Games", "video.ui": "Movies & TV",
    "wmplayer": "Media Player", "whatsapp": "WhatsApp", "whatsapp.root": "WhatsApp",
    "discord": "Discord", "telegram": "Telegram", "claude": "Claude",
    "chatgpt": "ChatGPT", "copilot": "Copilot", "snippingtool": "Snipping Tool",
    "taskmgr": "Task Manager", "systemsettings": "Settings", "calculatorapp": "Calculator",
}

# ---- Website detection from browser window titles ----
# (site name, regex). The regex must match a WHOLE title segment
# (segments are split at " - ", " | ", " / " etc.), case-insensitive.
# Use (?-i:...) for case-sensitive parts, like the single letter X.
SITE_RULES = [
    ("YouTube", r"youtube(?: music| studio)?"),
    ("Netflix", r"netflix"),
    ("Prime Video", r"(?:amazon )?prime video"),
    ("Hotstar", r"(?:jio)?hotstar|disney\+ hotstar"),
    ("Twitch", r"twitch"),
    ("Spotify", r"spotify(?: web player)?"),
    ("ChatGPT", r"chatgpt|chat gpt"),
    ("Claude", r"claude(?:\.ai)?"),
    ("Gemini", r"(?:google )?gemini"),
    ("Perplexity", r"perplexity(?: ai)?"),
    ("GitHub", r"github"),
    ("LeetCode", r"leetcode"),
    ("Stack Overflow", r"stack overflow|stack exchange"),
    ("Codeforces", r"codeforces"),
    ("HackerRank", r"hackerrank"),
    ("CodeChef", r"codechef"),
    ("Replit", r"replit"),
    ("Google Colab", r"colab|google colab"),
    ("Instagram", r"instagram(?: photos and videos)?"),
    ("X", r"(?-i:X)|twitter"),
    ("Facebook", r"facebook"),
    ("Reddit", r"reddit|r/\w+"),
    ("WhatsApp", r"whatsapp(?: web)?"),
    ("Discord", r"discord"),
    ("Telegram", r"telegram(?: web)?"),
    ("LinkedIn", r"linkedin"),
    ("Snapchat", r"snapchat"),
    ("Pinterest", r"pinterest"),
    ("Gmail", r"gmail"),
    ("Google Docs", r"google (?:docs|sheets|slides)"),
    ("Google Classroom", r"google classroom|classroom"),
    ("Notion", r"notion"),
    ("Wikipedia", r"wikipedia(?:, the free encyclopedia)?"),
    ("Coursera", r"coursera"),
    ("Khan Academy", r"khan academy"),
    ("GeeksforGeeks", r"geeksforgeeks"),
    ("W3Schools", r"w3schools(?:\.com)?"),
    ("Google Search", r"google search"),
]


def category_of(app):
    for cat, apps in CATEGORIES.items():
        if app in apps:
            return cat
    return "Other"


def state_dir():
    return os.path.dirname(default_db_path())


def default_db_path():
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    return os.path.join(base, "Cooked", "cooked.db")
