import http.client
import json
import threading
import unittest
from datetime import date, datetime, timedelta
from tests.helpers import temp_db
import demo
import server


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp, db = temp_db()
        now = datetime.now()
        start = datetime.combine(date.today() - timedelta(days=1), datetime.min.time()).timestamp() + 36000
        for app, off, dur in [("VS Code", 0, 7200), ("YouTube", 7200, 3600), ("Instagram", 10800, 1800)]:
            i = db.start_session(app, start + off)
            db.set_end(i, start + off + dur)
        cls.path = db.conn.execute("PRAGMA database_list").fetchone()[2]
        db.close()
        cls.yday = (date.today() - timedelta(days=1)).isoformat()
        cls.srv = server.make_server(cls.path, 0)
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown(); cls.srv.server_close(); cls.tmp.cleanup()

    def req(self, method, path, body=None, headers=None, host=True):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        h = dict(headers or {})
        if host:
            h["Host"] = f"127.0.0.1:{self.port}"
        c.putrequest(method, path, skip_host=True)
        for k, v in h.items():
            c.putheader(k, v)
        data = json.dumps(body).encode() if body is not None else b""
        if body is not None:
            c.putheader("Content-Length", str(len(data)))
        c.endheaders(data)
        r = c.getresponse()
        raw = r.read()
        c.close()
        return r.status, raw

    def post_headers(self, origin=True):
        h = {"Content-Type": "application/json"}
        if origin:
            h["Origin"] = f"http://127.0.0.1:{self.port}"
        return h

    def test_bound_to_loopback(self):
        self.assertEqual(self.srv.server_address[0], "127.0.0.1")

    def test_day_payload(self):
        st, raw = self.req("GET", f"/api/day?date={self.yday}")
        self.assertEqual(st, 200)
        d = json.loads(raw)
        self.assertEqual(d["total"], 12600)
        self.assertEqual(d["apps"][0]["name"], "VS Code")
        self.assertEqual(len(d["hours"]), 24)
        self.assertEqual(len(d["week"]), 7)
        self.assertTrue(d["has_data"])
        self.assertIsNone(d["prev_date"])  # earliest data day
        self.assertIsNotNone(d["next_date"])

    def test_history_endpoint(self):
        st, raw = self.req("GET", "/api/history")
        h = json.loads(raw)
        self.assertEqual(st, 200)
        self.assertEqual(h["days"][0]["date"], date.today().isoformat())
        self.assertFalse(h["days"][0]["tracked"])
        self.assertTrue(h["days"][1]["tracked"])
        self.assertEqual(h["days"][1]["total"], 12600)

    def test_empty_today(self):
        st, raw = self.req("GET", "/api/day")
        d = json.loads(raw)
        self.assertEqual(st, 200)
        self.assertFalse(d["has_data"])
        self.assertIsNone(d["next_date"])

    def test_bad_dates(self):
        self.assertEqual(self.req("GET", "/api/day?date=nope")[0], 400)
        future = (date.today() + timedelta(days=3)).isoformat()
        self.assertEqual(self.req("GET", f"/api/day?date={future}")[0], 400)

    def test_roast(self):
        st, raw = self.req("GET", f"/api/roast?date={self.yday}")
        self.assertEqual(st, 200)
        r = json.loads(raw)
        st, raw = self.req("GET", f"/api/roast?date={self.yday}&last={r['id']}")
        self.assertEqual(st, 200)

    def test_host_validation(self):
        self.assertEqual(self.req("GET", "/api/day", headers={"Host": "evil.example"}, host=False)[0], 403)
        self.assertEqual(self.req("GET", "/", headers={"Host": "evil.example:80"}, host=False)[0], 403)

    def test_static_and_traversal(self):
        st, raw = self.req("GET", "/")
        self.assertEqual(st, 200)
        self.assertIn(b"Cooked", raw)
        self.assertEqual(self.req("GET", "/app.js")[0], 200)
        self.assertEqual(self.req("GET", "/../config.py")[0], 404)
        self.assertEqual(self.req("GET", "/%2e%2e/config.py")[0], 404)

    def test_post_rules(self):
        self.assertEqual(self.req("POST", "/api/settings", {"strength": "soft"}, self.post_headers(origin=False))[0], 403)
        bad = self.post_headers(); bad["Origin"] = "http://evil.example"
        self.assertEqual(self.req("POST", "/api/settings", {"strength": "soft"}, bad)[0], 403)
        wrong_type = self.post_headers(); wrong_type["Content-Type"] = "text/plain"
        self.assertEqual(self.req("POST", "/api/settings", {"strength": "soft"}, wrong_type)[0], 415)
        self.assertEqual(self.req("POST", "/api/settings", {"strength": "nope"}, self.post_headers())[0], 400)
        self.assertEqual(self.req("POST", "/api/settings", {"popups": "yes"}, self.post_headers())[0], 400)
        self.assertEqual(self.req("POST", "/api/quit", {}, self.post_headers())[0], 404)  # no quit hook

    def test_settings_remembered(self):
        st, raw = self.req("POST", "/api/settings", {"strength": "parent", "popups": False}, self.post_headers())
        self.assertEqual(st, 200)
        s = json.loads(self.req("GET", "/api/settings")[1])
        self.assertEqual(s, {"strength": "parent", "popups": False})
        self.req("POST", "/api/settings", {"strength": "savage", "popups": True}, self.post_headers())

    def test_get_cannot_change_state(self):
        self.assertEqual(self.req("GET", "/api/settings?strength=soft")[0], 200)
        self.assertNotEqual(json.loads(self.req("GET", "/api/settings")[1])["strength"], "soft")

    def test_state_changing_get_is_not_allowed_on_post_route(self):
        self.assertEqual(self.req("GET", "/api/quit")[0], 404)


class DemoTests(unittest.TestCase):
    def test_demo_is_separate_and_triggers_here_we_go_again(self):
        import config
        import roasts
        import stats
        from db import Database
        path, tmp = demo.make_demo_db()
        try:
            self.assertNotEqual(path, config.default_db_path())
            self.assertNotIn("Cooked" + "\\cooked.db", path)
            db = Database(path)
            hits = 0
            for i in range(1, 7):
                s = stats.build_day(db, date.today() - timedelta(days=i))
                self.assertGreater(s["total"], 3600)
                if any(c["id"] == "again" for c in roasts.chart_captions(s)):
                    hits += 1
            self.assertGreaterEqual(hits, 5)
            db.close()
        finally:
            demo.cleanup(tmp)


if __name__ == "__main__":
    unittest.main()
