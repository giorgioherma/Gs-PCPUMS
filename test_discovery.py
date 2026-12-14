import unittest

from discovery import queue, review


class Discovery(unittest.TestCase):
    base = dict(listing="test/1", title="Gamming PC", observed_utc="2026-12-14T10:00Z")

    def test_description_and_tags(self):
        r = review(dict(self.base, description="MSI 3090 Ti Suprim X", tags="RTX3090",
                        specs="Ryzen 7 5800X3D B550M 32 GB"))
        self.assertEqual([x["token"] for x in r["hints"]],
                         ["3090 Ti", "RTX3090", "Ryzen 7 5800X3D", "B550M", "32 GB"])
        self.assertTrue(r["requires_review"])

    def test_image_only_and_access(self):
        p = dict(number=2, state="read", kind="screenshot", region="GPU-Z Name",
                 reading="GeForce RTX 2080 Ti")
        r = review(dict(self.base, images=[dict(number=1, state="blocked", reading="5090"), p]))
        self.assertEqual(r["inspected"], [2])
        self.assertEqual(r["hints"][0]["field"], "photo 2 screenshot GPU-Z Name")
        self.assertEqual(len(r["hints"]), 1)
        self.assertIn("photo 1 blocked", r["gaps"])
        self.assertTrue(r["requires_review"])

    def test_no_title_gate(self):
        r, = queue([dict(self.base, title="", images=[dict(number=1, state="unreadable",
                                                            kind="installed")])])
        self.assertEqual(r["hints"], [])
        self.assertTrue(r["requires_review"])

    def test_newest_replaces_old_hints(self):
        old = dict(self.base, description="RTX 4090")
        new = dict(self.base, description="senza GPU", observed_utc="2026-12-14T11:00Z")
        r, = queue([new, old, new])
        self.assertFalse(r["hints"])
        for field in ("tags", "terms", "description", "specs", "price"):
            self.assertNotEqual(review(old)["revision"], review(dict(old, **{field:"x"}))["revision"])
        self.assertNotEqual(review(old)["revision"], review(dict(old, images=[]))["revision"])

    def test_mentions_never_confirm_inclusion(self):
        for text in ("RX 6900 XT wie RTX 3090", "RTX 3090 Ti optional", "brez grafične",
                     "ohne Grafikkarte", "NO SCHEDA VIDEO", "3070 Ti difettosa"):
            r = review(dict(self.base, description=text))
            self.assertTrue(r["requires_review"])
            self.assertNotIn("confirmed", r)
