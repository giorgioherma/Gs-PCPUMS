"""Synthetic offline contracts, prepared for later execution. No live requests."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from acquisition import bolha
from acquisition.core import Journal, retry_after

try:
    from scrapy.http import HtmlResponse
except ImportError:
    HtmlResponse = None


PROFILE = json.loads((Path(__file__).parent / "acquisition/bolha.json").read_text())
PROFILE.update(category="gpu", entry=PROFILE["categories"][0]["url"])


class ProfileTests(unittest.TestCase):
    def test_prepared_profile_cannot_start(self):
        with self.assertRaisesRegex(ValueError, "disabled"):
            bolha.ready(PROFILE)
        profile = dict(PROFILE, live_enabled=True)
        with self.assertRaisesRegex(ValueError, "source-terms"):
            bolha.ready(profile)
        profile["access_review_proof"] = "synthetic access review"
        profile["extraction"] = dict(profile["extraction"], container_css=None)
        with self.assertRaisesRegex(ValueError, "selectors"):
            bolha.ready(profile)

    def test_category_allowlist_and_no_guessed_pagination(self):
        bolha.checked_url(PROFILE, PROFILE["entry"])
        bolha.checked_url(PROFILE, "https://www.bolha.com/robots.txt")
        for url in (PROFILE["entry"] + "?page=2", PROFILE["entry"] + "#fragment",
                    "https://www.bolha.com/procesorji", "http://www.bolha.com/graficne-kartice",
                    "https://other.invalid/graficne-kartice", "https://www.bolha.com:443/graficne-kartice"):
            with self.assertRaises(ValueError):
                bolha.checked_url(PROFILE, url)

    def test_dedicated_prices_and_contact_shapes(self):
        for text, expected in (("1.250,00 €", "1250.00"), ("EUR 25", "25.00"),
                               ("0,00 €", "0.00"), ("RTX 4090", None),
                               ("100 / 200 €", None), ("Po dogovoru", None),
                               ("250", None), ("100.50 €", None)):
            self.assertEqual(bolha.asking_price(text), expected)
        self.assertEqual(bolha.clean("Ryzen 9950X RTX 5090 CL 30-36-36-76"),
                         "Ryzen 9950X RTX 5090 CL 30-36-36-76")
        self.assertNotIn("123 456", bolha.clean("tel: +386 40 123 456"))

    def test_numeric_displayed_count_only(self):
        for text, expected in (("1.234 oglasov", 1234), ("24", 24),
                               ("1 234 rezultati", 1234), ("1-24 od 1.234", None),
                               ("<div>24</div>", None), ("seller name", None)):
            self.assertEqual(bolha.displayed_count(text), expected)

    def test_journal_resume_and_changed_profile_binding(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "journal.json"
            journal = Journal(path, bolha.scope(PROFILE), bolha.config(PROFILE), "manifest")
            page = dict(request_cursor=None, next_cursor="native-next", exhausted=False,
                        status="partial", observations=[{"listing_id": "one"}])
            journal.append(page)
            resumed = Journal(path, bolha.scope(PROFILE), bolha.config(PROFILE), "manifest")
            self.assertIsNone(resumed.state["pending"])
            resumed.replace_partial(dict(page, status="complete", observations=[{"listing_id": "two"}]))
            self.assertEqual(resumed.state["pending"], "native-next")
            self.assertEqual(len(resumed.state["pages"][0]["observations"]), 2)
            with self.assertRaisesRegex(ValueError, "Stale"):
                Journal(path, bolha.scope(PROFILE), bolha.config(dict(PROFILE, interval_seconds=60)), "manifest")
        self.assertEqual(retry_after("120", 0), 120)
        self.assertEqual(retry_after("Tue, 15 Dec 2026 00:01:00 GMT", 1797292800), 60)


@unittest.skipIf(HtmlResponse is None, "Optional installed Scrapy required")
class ExtractionTests(unittest.TestCase):
    def setUp(self):
        self.profile = copy.deepcopy(PROFILE)
        self.profile["pagination_query_keys"] = ["page"]  # synthetic only, not a source claim
        self.profile["extraction"].update(container_css="#synthetic-results", row_css=".row",
            link_css="a.title", title_css="a.title", price_css=".price", next_css="a[rel=next]",
            terminal_css=".synthetic-terminal")

    def extract(self, body):
        response = HtmlResponse(PROFILE["entry"], body=body.encode(), encoding="utf-8")
        return bolha.extract(response, self.profile, "2026-12-15T10:00:00Z", "synthetic fixture")

    def test_only_native_rows_keep_duplicate_unknown_and_numeric_prices(self):
        row = '<div class="row"><a class="title" href="/gpu/rtx-oglas-123">RTX 4090</a><span class="price">1.250,00 €</span></div>'
        unknown = '<div class="row"><a class="title" href="https://bolha.com/gpu/pc-oglas-124/">Generic PC</a><span class="price">Po dogovoru</span></div>'
        page = self.extract('<div id="synthetic-results">' + row + row + unknown + '</div>'
            '<aside>' + row + '</aside><a rel="next" href="?page=2">Naslednja</a>')
        self.assertEqual([r["listing_id"] for r in page["observations"]], ["123", "123", "124"])
        self.assertEqual(page["extraction"]["duplicates"], 1)
        self.assertEqual(page["extraction"]["numeric_prices"], 2)
        self.assertIsNone(page["observations"][-1]["material"]["price"])
        self.assertIsNone(page["observations"][0]["observed_utc"])
        self.assertEqual(page["status"], "complete")

    def test_missing_results_never_uses_sidebar_or_terminal(self):
        page = self.extract('<aside><a href="/gpu/rtx-oglas-123">RTX 4090</a></aside><div class="synthetic-terminal"></div>')
        self.assertEqual(page["observations"], [])
        self.assertEqual(page["status"], "partial")
        self.assertFalse(page["exhausted"])

    def test_bad_rows_or_next_keep_good_rows_partial(self):
        row = '<div class="row"><a class="title" href="/gpu/rtx-oglas-123">RTX 4090</a></div>'
        for tail in ('', '<a rel="next" href="https://other.invalid/">Next</a>'):
            page = self.extract('<div id="synthetic-results">' + row + '<div class="row"></div></div>' + tail)
            self.assertEqual(len(page["observations"]), 1)
            self.assertEqual(page["status"], "partial")
            self.assertFalse(page["exhausted"])
