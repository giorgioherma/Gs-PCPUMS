import json
from pathlib import Path
import unittest
from acquisition.bug_hr import clean, routes, extract, config
from acquisition_text import redact_title
from test_hwindex import CUT

try:
    from parsel import Selector
except ImportError:
    Selector=None

class ContactSanitizer(unittest.TestCase):
    def test_numeric_hardware_preserved_and_contacts_redacted(self):
        for title in ("[Prodaja] 16GB (2x8GB) DDR4-3600 CL14-14-14-34 1.4",
                      "[Prodaja] Gaming PC Ryzen7 7700 3080..",
                      "[Prodaja] Dell XPS 13 7390 512GB NVME RAM16GB i7 1",
                      "RXT 4090 24GB 1000 W", "Ryzen 7 5800X3D"):
            self.assertEqual(redact_title(title),title)
            self.assertEqual(clean(title),title)
        for text,contact in (("kontakt: 091 234 5678","091 234 5678"),
                             ("GPU +385 91 234 5678","+385 91 234 5678"),
                             ("GPU 091/234/5678","091/234/5678"),
                             ("GPU 777 123 456","777 123 456"),
                             ("GPU 777123456","777123456"),
                             ("GPU user@example.invalid","user@example.invalid")):
            self.assertNotIn(contact,redact_title(text))
            self.assertIn("[redacted]",redact_title(text))

    def test_forum_routes_stay_activity_unqualified(self):
        profiles=routes()
        self.assertEqual(len(profiles),2)
        self.assertTrue(all(not config(p)["qualified"] and config(p)["start_from_head"] for p in profiles))

@unittest.skipIf(Selector is None,"Optional existing forum selector dependency; run dedicated adapter CI")
class ForumExtraction(unittest.TestCase):
    def test_prior_scope_fixture_unchanged(self):
        root=Path(__file__).parent/"fixtures/acquisition"
        data=json.loads((root/"bug-board.expected.json").read_text())
        profile=dict(routes()[0],total_css=".total::text")
        class Response:
            def __init__(self):
                self.url=profile["entry"]
                self.selector=Selector(text=(root/"bug-board.html").read_text())
            def css(self,*a):return self.selector.css(*a)
        page=extract(Response(),profile,CUT,"synthetic prior board fixture")
        self.assertEqual([r["listing_id"] for r in page["observations"]],data["listing_ids"])
        self.assertEqual([r["material"]["title"] for r in page["observations"]],data["titles"])
        self.assertEqual(page["next_cursor"],data["next_cursor"])
        self.assertFalse(any("price" in r["material"] for r in page["observations"]))
        self.assertFalse(page["extraction"]["ordering_qualified"])
