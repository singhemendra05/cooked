"""Watches the foreground window and writes sessions to the database.

Recorder holds the rules (idle, sleep, midnight) and knows nothing about
Windows, so it can be unit-tested with fake ticks.
"""
import time
from datetime import date, datetime

import config
import detect


def start_of_day(ts):
    d = datetime.fromtimestamp(ts).date()
    return datetime.combine(d, datetime.min.time()).timestamp()


class Recorder:
    def __init__(self, db):
        self.db = db
        self.cur = None          # dict: id, app, start, end, video
        self.last_tick = None
        self.last_flush = 0.0

    def tick(self, now, app, idle_s, is_video=False):
        """Feed one observation. app is None for lock screen / no window.
        Returns True if this second was counted as screen time."""
        # Sleep or suspend: the clock jumped, so do not bridge the gap.
        if self.last_tick is not None and now - self.last_tick > config.GAP_LIMIT:
            self._close()
        self.last_tick = now

        counted = app is not None and (
            idle_s < config.IDLE_LIMIT
            or (is_video and idle_s < config.VIDEO_IDLE_CAP))

        if not counted:
            if self.cur is not None and app is not None:
                # Went idle: take back the idle stretch (only a capped amount
                # for video, which keeps counting while you just watch).
                allowance = config.VIDEO_IDLE_CAP if self.cur["video"] else 0.0
                limit = (now - idle_s) + allowance
                self.cur["end"] = max(self.cur["start"], min(self.cur["end"], limit))
            self._close()
            return False

        start_time = now
        if self.cur is not None:
            # Crossed midnight: end the old row exactly at 00:00.
            if date.fromtimestamp(self.cur["start"]) != date.fromtimestamp(now):
                midnight = start_of_day(now)
                same_app = self.cur["app"] == app
                self._close(end=midnight)
                if same_app:
                    start_time = midnight
            elif self.cur["app"] != app:
                self.cur["end"] = now    # app switch: no gap between sessions
                self._close()

        if self.cur is None:
            sid = self.db.start_session(app, start_time)
            self.cur = {"id": sid, "app": app, "start": start_time,
                        "end": start_time, "video": is_video}
            self.last_flush = now
        self.cur["end"] = now
        self.cur["video"] = is_video
        if now - self.last_flush >= config.FLUSH_EVERY:
            self.db.set_end(self.cur["id"], self.cur["end"])
            self.last_flush = now
        return True

    def _close(self, end=None):
        if self.cur is not None:
            if end is not None:
                self.cur["end"] = max(self.cur["start"], end)
            self.db.set_end(self.cur["id"], self.cur["end"])
            self.cur = None

    def close(self):
        self._close()


def sample_system():
    """One real observation: (app, idle_seconds, is_video). The window title
    is used inside resolve_app and thrown away right here."""
    import winapi
    idle = winapi.idle_seconds()
    fg = winapi.get_foreground()
    if fg is None:
        return None, idle, False
    exe, title = fg
    app = detect.resolve_app(exe, title)
    return app, idle, detect.is_video(app, exe)


def run_tracker(db_path, stop_event, on_tick=None, log=None):
    """Loop until stop_event is set. on_tick(now, app_or_None) is optional."""
    from db import Database
    db = Database(db_path)
    rec = Recorder(db)
    try:
        while not stop_event.is_set():
            now = time.time()
            try:
                app, idle, video = sample_system()
                counted = rec.tick(now, app, idle, video)
                if on_tick:
                    on_tick(now, app if counted else None)
            except Exception as exc:  # keep tracking even if one tick fails
                if log:
                    log(f"tracker error: {type(exc).__name__}")
            stop_event.wait(config.TICK)
    finally:
        rec.close()
        db.close()
