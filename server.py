"""Local dashboard server. 127.0.0.1 only; Host/Origin checked."""
import json
import random
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import config
import roasts
import stats
from db import Database

WEB_DIR = Path(__file__).parent / "web"
STATIC = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
}
CSP = ("default-src 'self'; img-src 'self' data: blob:; style-src 'self'; "
       "script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")


def read_settings(db):
    strength = db.get_setting("strength", roasts.DEFAULT_STRENGTH)
    if strength not in roasts.STRENGTHS:
        strength = roasts.DEFAULT_STRENGTH
    return {"strength": strength, "popups": db.get_setting("popups", "1") == "1"}


class CookedServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False   # on Windows this flag would let others share our port

    def __init__(self, port, db_path, mode="real", on_quit=None):
        super().__init__((config.HOST, port), Handler)
        self.db_path, self.mode, self.on_quit = db_path, mode, on_quit
        p = self.server_address[1]
        self.allowed_hosts = {f"127.0.0.1:{p}", f"localhost:{p}"}
        self.allowed_origins = {f"http://{h}" for h in self.allowed_hosts}


class Handler(BaseHTTPRequestHandler):
    server_version = "Cooked"

    def log_message(self, *args):   # stay quiet
        pass

    # ---- helpers ----
    def _send(self, code, body, ctype):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code, obj):
        self._send(code, json.dumps(obj), "application/json; charset=utf-8")

    def _host_ok(self):
        # Blocks DNS-rebinding: a hostile site pointing at 127.0.0.1 has the
        # wrong Host header.
        if self.headers.get("Host", "").lower() not in self.server.allowed_hosts:
            self._json(403, {"error": "bad host"})
            return False
        return True

    def _day_param(self, query):
        raw = query.get("date", [""])[0]
        day = date.fromisoformat(raw) if raw else date.today()
        if day > date.today():
            raise ValueError("future date")
        return day

    # ---- routes ----
    def do_GET(self):
        if not self._host_ok():
            return
        url = urlparse(self.path)
        query = parse_qs(url.query)
        if url.path in STATIC:
            name, ctype = STATIC[url.path]
            self._send(200, (WEB_DIR / name).read_bytes(), ctype)
            return
        if url.path not in ("/api/day", "/api/roast", "/api/settings", "/api/history"):
            self._json(404, {"error": "not found"})
            return
        db = Database(self.server.db_path)
        try:
            settings = read_settings(db)
            if url.path == "/api/settings":
                self._json(200, settings)
            elif url.path == "/api/history":
                h = stats.build_history(db, date.today())
                h["mode"] = self.server.mode
                self._json(200, h)
            elif url.path == "/api/day":
                self._json(200, self._day_payload(db, self._day_param(query), settings))
            else:
                self._json(200, self._roast_payload(db, self._day_param(query), settings, query))
        except ValueError:
            self._json(400, {"error": "bad request"})
        except Exception:
            self._json(500, {"error": "server error"})
        finally:
            db.close()

    def do_POST(self):
        # Read the (small) body before any reply. Closing with unread data makes
        # Windows abort the connection, and the client never sees our answer.
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        body = self.rfile.read(length) if 0 < length <= 1024 else b""
        if not self._host_ok():
            return
        # State-changing: require a same-origin Origin header and JSON body
        # (a cross-site form cannot send either).
        if self.headers.get("Origin") not in self.server.allowed_origins:
            self._json(403, {"error": "bad origin"})
            return
        if not self.headers.get("Content-Type", "").startswith("application/json"):
            self._json(415, {"error": "json only"})
            return
        path = urlparse(self.path).path
        if path == "/api/quit":
            if self.server.on_quit is None:
                self._json(404, {"error": "not found"})
                return
            self._json(200, {"ok": True})
            self.server.on_quit()
            return
        if path != "/api/settings":
            self._json(404, {"error": "not found"})
            return
        try:
            data = json.loads(body)   # empty (missing or too big) is also an error
            if not isinstance(data, dict):
                raise ValueError
        except (ValueError, json.JSONDecodeError):
            self._json(400, {"error": "bad request"})
            return
        db = Database(self.server.db_path)
        try:
            if "strength" in data:
                if data["strength"] not in roasts.STRENGTHS:
                    raise ValueError
                db.set_setting("strength", data["strength"])
            if "popups" in data:
                if not isinstance(data["popups"], bool):
                    raise ValueError
                db.set_setting("popups", "1" if data["popups"] else "0")
            self._json(200, read_settings(db))
        except ValueError:
            self._json(400, {"error": "bad request"})
        finally:
            db.close()

    # ---- payloads ----
    def _day_payload(self, db, day, settings):
        st = stats.build_day(db, day)
        strength = settings["strength"]
        apps = []
        for name, sec in sorted(st["apps"].items(), key=lambda kv: -kv[1]):
            cat = config.category_of(name)
            apps.append({"name": name, "category": cat, "seconds": round(sec),
                         "roast": roasts.app_roast(name, cat, sec, strength)})
        week = stats.build_week(db, day)
        first = db.first_start()
        has_prev = first is not None and day > date.fromtimestamp(first)
        hours = [{"total": round(st["hours"][h]),
                  "cats": {c: round(st["hours_cat"][c][h]) for c in st["cats"]}}
                 for h in range(24)]
        return {
            "date": day.isoformat(), "is_today": day == date.today(),
            "mode": self.server.mode, "settings": settings,
            "strengths": roasts.STRENGTHS, "categories": config.CATEGORY_NAMES,
            "has_data": st["total"] >= 60, "total": round(st["total"]),
            "cooked": {"score": st["score"], "stage": st["stage"]},
            "title": st["title"], "apps": apps, "hours": hours,
            "category_seconds": {c: round(v) for c, v in st["cats"].items()},
            "switches": st["switches"],
            "longest": {"seconds": round(st["longest_s"]), "app": st["longest_app"]},
            "week": week, "week_captions": roasts.week_captions(week),
            "hour_captions": roasts.chart_captions(st),
            "line": st["line"], "line_captions": roasts.line_captions(st["line"]),
            "prev_date": (day - timedelta(days=1)).isoformat() if has_prev else None,
            "next_date": (day + timedelta(days=1)).isoformat() if day < date.today() else None,
        }

    def _roast_payload(self, db, day, settings, query):
        st = stats.build_day(db, day)
        last = query.get("last", [""])[0]
        # First load: same roast all day (seeded). "Roast me again": random.
        rng = random.Random() if last else random.Random(f"{day}|{settings['strength']}")
        return roasts.pick_roast(st, settings["strength"], rng, last or None)


def make_server(db_path, port=config.PORT, mode="real", on_quit=None):
    return CookedServer(port, db_path, mode, on_quit)
