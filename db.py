"""SQLite storage. One table of sessions plus a tiny settings table."""
import os
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    app     TEXT NOT NULL,
    started REAL NOT NULL,   -- unix time
    ended   REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sessions_started ON sessions(started);
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""


class Database:
    """Each thread should create its own Database object."""

    def __init__(self, path):
        folder = os.path.dirname(os.path.abspath(path))
        os.makedirs(folder, exist_ok=True)
        self.conn = sqlite3.connect(path, timeout=5)
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA synchronous=NORMAL")
        self.conn.executescript(SCHEMA)

    def start_session(self, app, start):
        cur = self.conn.execute(
            "INSERT INTO sessions(app, started, ended) VALUES (?, ?, ?)", (app, start, start))
        self.conn.commit()
        return cur.lastrowid

    def set_end(self, session_id, end):
        self.conn.execute("UPDATE sessions SET ended=? WHERE id=?", (end, session_id))
        self.conn.commit()

    def sessions_between(self, lo, hi):
        """Rows overlapping [lo, hi), as (app, started, ended)."""
        return self.conn.execute(
            "SELECT app, started, ended FROM sessions WHERE ended > ? AND started < ? "
            "ORDER BY started", (lo, hi)).fetchall()

    def first_start(self):
        row = self.conn.execute("SELECT MIN(started) FROM sessions").fetchone()
        return row[0]

    def get_setting(self, key, default=None):
        row = self.conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row[0] if row else default

    def set_setting(self, key, value):
        self.conn.execute(
            "INSERT INTO settings(key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, str(value)))
        self.conn.commit()

    def close(self):
        self.conn.close()
