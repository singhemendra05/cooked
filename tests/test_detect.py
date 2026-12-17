import unittest
from tests import helpers  # noqa: F401
from detect import detect_site, resolve_app, is_video


class DetectTests(unittest.TestCase):
    def test_common_sites(self):
        cases = {
            "Lo-fi beats - YouTube - Google Chrome": "YouTube",
            "(3) WhatsApp - Microsoft\u200b Edge": "WhatsApp",
            "ChatGPT": "ChatGPT",
            "New chat - Claude": "Claude",
            "GitHub - user/repo: stuff - Mozilla Firefox": "GitHub",
            "repo: description \u00b7 GitHub": "GitHub",
            "Instagram": "Instagram",
            "Home / X": "X",
            "(2) Home / X - Brave": "X",
            "Two Sum - LeetCode": "LeetCode",
            "python - how to - Stack Overflow": "Stack Overflow",
            "Inbox (5) - me@example.com - Gmail": "Gmail",
            "Netflix": "Netflix",
        }
        for title, site in cases.items():
            self.assertEqual(detect_site(title), site, title)

    def test_no_naive_substring_matches(self):
        for title in ["Mix of X and Y", "Exodus X-ray - Wikipedia article",
                      "How to build a youtube clone tutorial", "Next Box", "x marks the spot",
                      "Why I left github for good", "Max - Sports"]:
            self.assertIsNone(detect_site(title), title)

    def test_x_is_case_sensitive(self):
        self.assertIsNone(detect_site("Home / x"))

    def test_resolve_app(self):
        self.assertEqual(resolve_app("chrome.exe", "Cats - YouTube - Google Chrome"), "YouTube")
        self.assertEqual(resolve_app("msedge.exe", "random page"), "Browser (other)")
        self.assertEqual(resolve_app("Code.exe", "secret.py"), "VS Code")
        self.assertEqual(resolve_app("my_tool.exe", ""), "My Tool")

    def test_never_returns_title(self):
        title = "SUPERSECRET diary - Notepad"
        for exe in ("notepad.exe", "chrome.exe", "weird.exe"):
            self.assertNotIn("SUPERSECRET", resolve_app(exe, title))

    def test_video(self):
        self.assertTrue(is_video("YouTube", "chrome.exe"))
        self.assertTrue(is_video("VLC", "vlc.exe"))
        self.assertFalse(is_video("VS Code", "code.exe"))


if __name__ == "__main__":
    unittest.main()
