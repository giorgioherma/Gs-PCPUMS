import unittest
import acquisition_c03_forums as a
try:
    import lxml
except ImportError:
    lxml=None
CUT="2026-12-16T05:00:00Z"
@unittest.skipIf(lxml is None,"Existing optional selector dependency")
class ItalianForumTests(unittest.TestCase):
    def test_vbulletin(self):
        r=a.route("hardware-upgrade")
        body='<table><tr><td><a id="thread_title_123" href="showthread.php?s=abc&amp;t=123">[MI] Ryzen 7 5800X3D 200 €</a></td></tr><tr><td><a id="thread_title_123" href="showthread.php?t=123">[MI] Ryzen 7 5800X3D 200 €</a></td></tr><tr><td><a id="thread_title_4" href="showthread.php?t=5">GPU</a></td></tr><tr><td><b>Importante:</b><a id="thread_title_6" href="showthread.php?t=6">Regolamento</a></td></tr></table>'
        p,s=a.extract(body,r,CUT,"synthetic")
        self.assertEqual(s["parsed"],1);self.assertEqual(s["duplicate_cards"],1);self.assertEqual(s["rejected"],1)
        self.assertEqual(s["skipped_non_sale_or_sticky"],1)
        x=p["observations"][0]
        self.assertEqual(x["url"],"https://www.hwupgrade.it/forum/showthread.php?t=123")
        self.assertNotIn("price",x["material"]);self.assertNotIn("first_post_utc",x)
    def test_xenforo(self):
        r=a.route("toms-hardware-it")
        body='<div><div class="structItem--thread"><div class="structItem-title"><a href="/threads/gpu.123/latest">RTX 3090</a></div><div class="structItem-startDate"><time datetime="2026-12-14T12:00:00+01:00"></time></div><time datetime="2026-12-15T12:00:00+01:00"></time></div><div class="structItem--thread is-sticky"><div class="structItem-title"><a href="/threads/guide.234/">Guida</a></div></div><div class="structItem--thread"><div class="structItem-title"><a href="/threads/wanted.333/">[MI] Cerco CPU</a></div></div></div>'
        p,s=a.extract(body,r,CUT,"synthetic")
        self.assertEqual(s["parsed"],1);self.assertEqual(s["skipped_non_sale_or_sticky"],2)
        x=p["observations"][0];self.assertEqual(x["first_post_utc"],"2026-12-14T11:00:00Z")
        self.assertEqual(x["url"],"https://forum.tomshw.it/threads/gpu.123/")
        self.assertNotIn("price",x["material"])
        self.assertFalse(r["config"]["qualified"])
    def test_conflict_and_malformed(self):
        r=a.route("toms-hardware-it")
        body='<div><div class="structItem--thread"><div class="structItem-title"><a href="/threads/a.123/">GPU</a></div></div><div class="structItem--thread"><div class="structItem-title"><a href="/threads/b.123/">CPU</a></div></div><div class="structItem--thread"></div></div>'
        p,s=a.extract(body,r,CUT,"synthetic");self.assertEqual(s["conflicting_ids"],1);self.assertEqual(s["rejected"],1);self.assertEqual(p["observations"],[])
        self.assertEqual(a.extract("<html>challenge</html>",r,CUT,"synthetic")[0]["status"],"partial")
