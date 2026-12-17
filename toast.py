"""Small pop-up that appears after a long entertainment/social streak.

Tkinter is not thread safe, so ONE thread (ToastUI) owns every Tk object.
Other threads only put messages on a queue.
"""
import queue
import threading

import config


class Streak:
    """Tracks continuous entertainment/social time. Pure logic, easy to test."""

    def __init__(self, threshold=config.TOAST_AFTER, cooldown=config.TOAST_COOLDOWN,
                 grace=config.TOAST_GRACE):
        self.threshold, self.cooldown, self.grace = threshold, cooldown, grace
        self.start = None
        self.last_bad = None
        self.last_fired = None

    def update(self, now, is_bad):
        """Call once per tick. Returns True when a toast should be shown."""
        if not is_bad:
            if self.last_bad is not None and now - self.last_bad > self.grace:
                self.start = None
            return False
        if self.last_bad is not None and now - self.last_bad > self.grace:
            self.start = None          # long break (or sleep): new streak
        if self.start is None:
            self.start = now
        self.last_bad = now
        if now - self.start >= self.threshold and (
                self.last_fired is None or now - self.last_fired >= self.cooldown):
            self.last_fired = now
            return True
        return False

    def minutes(self, now):
        return 0 if self.start is None else (now - self.start) / 60.0


class ToastUI(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True, name="toast-ui")
        self.q = queue.Queue()
        self.ok = True

    def show(self, title, text):
        self.q.put((title, text))

    def stop(self):
        self.q.put(None)

    def run(self):
        try:
            import tkinter as tk
        except ImportError:
            self.ok = False
            return
        root = tk.Tk()
        root.withdraw()

        def poll():
            try:
                while True:
                    item = self.q.get_nowait()
                    if item is None:
                        root.destroy()
                        return
                    self._popup(tk, root, *item)
            except queue.Empty:
                pass
            root.after(400, poll)

        root.after(400, poll)
        root.mainloop()

    def _popup(self, tk, root, title, text):
        win = tk.Toplevel(root)
        win.withdraw()
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.configure(bg="#ff6a2b")
        body = tk.Frame(win, bg="#1d1916", padx=14, pady=10)
        body.pack(padx=2, pady=2)
        tk.Label(body, text=title, bg="#1d1916", fg="#ffd23f",
                 font=("Segoe UI", 10, "bold"), anchor="w").pack(fill="x")
        tk.Label(body, text=text, bg="#1d1916", fg="#f5ecdc", font=("Segoe UI", 10),
                 wraplength=300, justify="left").pack(fill="x", pady=(4, 0))
        win.update_idletasks()
        w, h = win.winfo_reqwidth(), win.winfo_reqheight()
        x = win.winfo_screenwidth() - w - 24
        y = win.winfo_screenheight() - h - 64
        win.geometry(f"+{x}+{y}")
        _no_focus(win)
        win.deiconify()
        win.bind("<Button-1>", lambda e: win.destroy())
        win.after(9000, win.destroy)


def _no_focus(win):
    """Mark the window so clicking/showing it never steals keyboard focus."""
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.WinDLL("user32")
        user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
        user32.GetAncestor.restype = wintypes.HWND
        user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
        user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
        user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
        user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
        hwnd = user32.GetAncestor(win.winfo_id(), 2) or win.winfo_id()  # 2 = GA_ROOT
        style = user32.GetWindowLongPtrW(hwnd, -20)  # GWL_EXSTYLE
        # NOACTIVATE (never focus) + TOOLWINDOW (no taskbar button)
        user32.SetWindowLongPtrW(hwnd, -20, style | 0x08000000 | 0x80)
    except Exception:
        pass
