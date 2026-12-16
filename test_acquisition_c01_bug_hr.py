import unittest
try:from parsel import Selector
except ImportError:Selector=None
from pathlib import Path
CUT="2026-12-16T00:00:00Z"
@unittest.skipIf(Selector is None,"Existing optional selector dependency")
class BugGate(unittest.TestCase):
    def test_board_dedup_and_repeat(self):
        import acquisition_c01_bug_hr as a
        body=(Path(__file__).parent/"fixtures/acquisition/bug-board.html").read_text()
        p,s=a.extract(body,a.route(),CUT,"fixture")
        self.assertEqual(s["duplicates"],1);self.assertEqual(s["parsed"],2)
        self.assertEqual(p["observations"],a.extract(body,a.route(),CUT,"fixture")[0]["observations"])
        self.assertEqual(p["status"],"partial")
    def test_conflict(self):
        import acquisition_c01_bug_hr as a
        body='<div id="maincontent"><div class="f_tablica"><table><tr><td><a href="/forum/topic/x/123.aspx">RTX 3090</a></td></tr><tr><td><a href="/forum/topic/x/123.aspx">RTX 3080</a></td></tr></table></div></div>'
        p,s=a.extract(body,a.route(),CUT,"fixture")
        self.assertEqual(s["conflicts"],1);self.assertFalse(p["observations"])
