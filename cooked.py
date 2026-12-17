"""Cooked: iOS-style Screen Time for Windows that roasts you.

    python cooked.py            track + open the dashboard
    python cooked.py --demo     fake data in a temporary database
"""
import argparse
import os
import sys
import threading
import time
import webbrowser

import config


def log_to_file():
    """pythonw has no console; send prints to a log file (never window titles)."""
    folder = os.path.dirname(config.default_db_path())
    os.makedirs(folder, exist_ok=True)
    sys.stdout = sys.stderr = open(os.path.join(folder, "cooked.log"), "a", buffering=1)


def start_server(db_path, mode, on_quit, preferred_port):
    import server
    for port in range(preferred_port, preferred_port + 10):
        try:
            return server.make_server(db_path, port, mode, on_quit)
        except OSError:
            continue
    raise SystemExit("No free port for the dashboard.")


def make_tick_handler(db_path, toaster):
    """Returns a function called every second that decides about pop-ups."""
    import random
    import roasts
    from db import Database
    from toast import Streak

    streak = Streak()
    state = {"db": None, "checked": 0.0, "settings": {"popups": True, "strength": roasts.DEFAULT_STRENGTH}}

    def on_tick(now, app):
        if now - state["checked"] > 30:   # re-read settings every 30 s
            state["checked"] = now
            if state["db"] is None:       # sqlite objects stay in the thread that made them
                state["db"] = Database(db_path)
            db = state["db"]
            state["settings"] = {
                "popups": db.get_setting("popups", "1") == "1",
                "strength": db.get_setting("strength", roasts.DEFAULT_STRENGTH)}
        bad = app is not None and config.category_of(app) in ("Entertainment", "Social")
        if streak.update(now, bad) and state["settings"]["popups"]:
            text = roasts.toast_roast(app, streak.minutes(now), state["settings"]["strength"], random.Random())
            toaster.show("Cooked", text)
    return on_tick


PORT_FILE = "port.txt"
MUTEX_NAME = "Local\\CookedTracker"


def port_file():
    return os.path.join(config.state_dir(), PORT_FILE)


def running_port(default):
    """Port of the already-running instance (it writes port.txt)."""
    try:
        with open(port_file()) as f:
            return int(f.read().strip())
    except (OSError, ValueError):
        return default


def main(argv=None, mutex_name=MUTEX_NAME):
    p = argparse.ArgumentParser(description="Cooked: roasting screen time tracker")
    p.add_argument("--demo", action="store_true", help="fake data, temporary database, no tracking")
    p.add_argument("--no-browser", action="store_true", help="do not open the browser")
    p.add_argument("--no-tracker", action="store_true", help="dashboard only")
    p.add_argument("--no-popups", action="store_true", help="never show pop-ups")
    p.add_argument("--db", help="database file (default: %%LOCALAPPDATA%%\\Cooked\\cooked.db)")
    p.add_argument("--port", type=int, default=config.PORT)
    p.add_argument("--test-toast", action="store_true", help="show one test pop-up and exit")
    args = p.parse_args(argv)

    if sys.stdout is None or sys.executable.lower().endswith("pythonw.exe"):
        log_to_file()

    if args.test_toast:
        from toast import ToastUI
        t = ToastUI()
        t.start()
        t.show("Cooked", "Test pop-up. If you can read this, toasts work.")
        time.sleep(3)
        t.stop()
        return 0

    stop = threading.Event()
    demo_tmp = None
    toaster = None
    tracker_thread = None

    if args.demo:
        import demo
        db_path, demo_tmp = demo.make_demo_db()
        mode = "demo"
        print("DEMO mode: fake data in a temporary database. Nothing is being tracked.")
    else:
        db_path = args.db or config.default_db_path()
        mode = "real"
        if not args.no_tracker:
            import winapi
            if not winapi.acquire_single_instance(mutex_name):
                # Tracker already running in the background: just show its dashboard.
                print("Cooked is already running. Opening its dashboard.")
                if not args.no_browser:
                    webbrowser.open(f"http://{config.HOST}:{running_port(args.port)}/")
                return 0

    srv = start_server(db_path, mode, stop.set, args.port)
    url = f"http://{config.HOST}:{srv.server_address[1]}/"

    if mode == "real" and not args.no_tracker:
        import tracker
        on_tick = None
        if not args.no_popups:
            from toast import ToastUI
            toaster = ToastUI()
            toaster.start()
            on_tick = make_tick_handler(db_path, toaster)
        tracker_thread = threading.Thread(
            target=tracker.run_tracker, args=(db_path, stop, on_tick, print),
            name="tracker", daemon=True)
        tracker_thread.start()
        try:
            os.makedirs(config.state_dir(), exist_ok=True)
            with open(port_file(), "w") as f:
                f.write(str(srv.server_address[1]))
        except OSError:
            pass
        print("Tracking started.")

    threading.Thread(target=srv.serve_forever, name="server", daemon=True).start()
    print(f"Dashboard: {url}   (Ctrl+C to stop)")
    if not args.no_browser:
        webbrowser.open(url)

    try:
        while not stop.wait(0.5):
            pass
    except KeyboardInterrupt:
        stop.set()
    finally:
        srv.shutdown()
        srv.server_close()
        if tracker_thread:
            tracker_thread.join(timeout=5)
        if toaster:
            toaster.stop()
        if tracker_thread:
            try:
                os.remove(port_file())
            except OSError:
                pass
        if demo_tmp:
            import demo
            demo.cleanup(demo_tmp)
    print("Bye.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
