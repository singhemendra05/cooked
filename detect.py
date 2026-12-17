"""Turn (process name, window title) into an app/site name.

PRIVACY: the title is only used to pick a name from a fixed list. The title
itself is never stored, printed or returned.
"""
import re
import unicodedata

import config

# Browser name tacked onto the end of every title, e.g. " - Google Chrome".
_BROWSER_SUFFIX = re.compile(
    r"\s+[-\u2013\u2014]\s+(?:google chrome|microsoft edge|mozilla firefox|brave|"
    r"opera|vivaldi|chromium)\s*$", re.IGNORECASE)
_SEPARATORS = re.compile(r"\s+[-\u2013\u2014|\u00b7\u2022/]\s+")
_NOTIFY_COUNT = re.compile(r"^\(\d+\)\s*")  # "(3) WhatsApp"

_RULES = [(name, re.compile(rx, re.IGNORECASE)) for name, rx in config.SITE_RULES]


def _clean(title):
    # Edge puts invisible characters in its name; remove them.
    title = "".join(ch for ch in title if unicodedata.category(ch) not in ("Cf", "Cc"))
    return title.strip()


def detect_site(title):
    """Return a site name or None. Matches whole title segments only, so a
    page called 'Mix of X and Y' is NOT mistaken for the site X."""
    title = _BROWSER_SUFFIX.sub("", _clean(title or ""))
    segments = [_NOTIFY_COUNT.sub("", s).strip() for s in _SEPARATORS.split(title)]
    segments = [s for s in segments if s]
    if not segments:
        return None
    # Site names usually sit at the end ("Page - YouTube") or alone at the
    # start ("GitHub - user/repo"). Check the last 3 segments and the first.
    candidates = segments[-1:-4:-1] + segments[:1]
    for seg in candidates:
        for name, rx in _RULES:
            if rx.fullmatch(seg):
                return name
    return None


def resolve_app(exe, title):
    """exe: process file name like 'chrome.exe'. Returns the display name."""
    name = exe.lower()
    if name.endswith(".exe"):
        name = name[:-4]
    if name in config.BROWSERS:
        return detect_site(title) or "Browser (other)"
    if name == "applicationframehost":  # Store/UWP apps share this process
        return detect_site(title) or "Windows app"
    if name in config.PROCESS_NAMES:
        return config.PROCESS_NAMES[name]
    return name.replace("_", " ").replace("-", " ").title()


def is_video(app, exe):
    name = exe.lower()
    if name.endswith(".exe"):
        name = name[:-4]
    return app in config.VIDEO_SITES or name in config.VIDEO_PLAYERS
