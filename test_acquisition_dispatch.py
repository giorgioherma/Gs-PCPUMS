import unittest
import acquisition_dispatch as d

STAMP="2026-12-16T00:00:00Z"

class DispatchTests(unittest.TestCase):
    def test_all_partial_routes_unqualified(self):
        self.assertEqual(len(d.sources()),36)
        for source in d.sources():
            with self.subTest(source=source):
                p=d.prepare(source)
                self.assertFalse(p["enabled"])
                self.assertFalse(p["config"]["qualified"])
                self.assertTrue(p["entry"].startswith("https://"))
    def test_no_candidate_or_held_route(self):
        for source in ("ebay","bolha","maltapark","soov","okidoki","tradera","unknown"):
            with self.subTest(source=source),self.assertRaises(ValueError):
                d.prepare(source)
    def test_reject_modified_plan(self):
        p=d.prepare("ss-com")
        p["enabled"]=True
        with self.assertRaises(ValueError):
            d.parse(p,b"<html/>",STAMP,"fixture")
    def test_feed_shape_not_operational_completion(self):
        p=d.prepare("bazos-cz")
        raw=b'<rss version="2.0"><channel><title>Fixture</title><item><title>GPU</title><link>https://pc.bazos.cz/inzerat/123/gpu.php</link><pubDate>Wed, 16 Dec 2026 00:00:00 GMT</pubDate><description>GPU</description></item></channel></rss>'
        out=d.parse(p,raw,STAMP,"fixture")
        self.assertEqual(out["parsed"],1)
        self.assertEqual(out["pages"][0]["status"],"partial")
        self.assertFalse(out["ordering_qualified"])
        self.assertIsNone(out["pages"][0]["next_cursor"])
