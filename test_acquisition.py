import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import discovery_index as di
from acquisition.core import Journal, plan, retry_after
from acquisition.bug_hr import checked_url, config, extract, scope
import test_incremental_lookup as existing_fixtures
from test_median_screening import run, CUT, LATER
import hybrid_storage as hs

try:
    from scrapy.http import HtmlResponse, Request
except ImportError:
    HtmlResponse = None

ROOT = Path(__file__).parent
PROFILE = json.loads((ROOT / "acquisition/bug_hr.json").read_text())


class JournalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "journal.json"
        self.j = Journal(self.path, scope(PROFILE), PROFILE["ordering"], "manifest")

    def test_retry_after(self):
        self.assertEqual(retry_after("120", 0), 120)
        self.assertEqual(retry_after("Tue, 15 Dec 2026 00:01:00 GMT", 1797292800), 60)
        for value in (None, "-1", "tomorrow"):
            self.assertEqual(retry_after(value, 0), 0)

    def test_resume_partial_preserves_rows_and_binding(self):
        page = dict(request_cursor=None, next_cursor="p2", exhausted=False,
                    status="partial", observations=[{"listing_id": "one"}])
        self.j.append(page)
        j = Journal(self.path, scope(PROFILE), PROFILE["ordering"], "manifest")
        self.assertIsNone(j.state["pending"])
        j.replace_partial(dict(page, status="complete", observations=[{"listing_id": "two"}]))
        self.assertEqual(j.state["pending"], "p2")
        self.assertEqual(len(j.state["pages"][0]["observations"]), 2)
        with self.assertRaisesRegex(ValueError, "Stale"):
            Journal(self.path, scope(PROFILE), PROFILE["ordering"], "other-manifest")
        data = json.loads(self.path.read_text())
        data["pending"] = "corrupt"
        self.path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "Corrupt"):
            Journal(self.path, scope(PROFILE), PROFILE["ordering"], "manifest")


@unittest.skipIf(HtmlResponse is None, "Optional acquisition tool requires installed Scrapy; engine stays stdlib")
class BugExtractionTests(unittest.TestCase):
    def response(self, body):
        return HtmlResponse(PROFILE["entry"], body=body.encode(), encoding="utf-8")

    @staticmethod
    def board(body):
        return '<div id="maincontent"><div class="f_tablica"><table><tr><td>' + body + '</td></tr></table></div></div>'

    def test_live_structure_regression_excludes_sidebar_and_preserves_board(self):
        # Synthetic reproduction of the independently observed 30 + 80 link shape.
        board_rows = [f'<a href="/forum/topic/x/{i}.aspx">Board {i}</a>' for i in range(1000, 1030)]
        side_rows = [f'<li><a href="/forum/topic/x/{i}.aspx">Sidebar {i}</a></li>' for i in range(2000, 2080)]
        body = self.board('</td></tr><tr><td>'.join(board_rows))
        body += '<div id="ctl00_oRightMenu"><ul id="activetopicsholder">' + ''.join(side_rows) + '</ul></div>'
        body += '<a rel="next" href="?sort=act&amp;page=2">Next</a>'
        page = extract(self.response(body), PROFILE, CUT, "synthetic live structure reproduction")
        self.assertEqual([r["listing_id"] for r in page["observations"]], [str(i) for i in range(1000, 1030)])
        self.assertEqual([r["material"]["title"] for r in page["observations"]], [f"Board {i}" for i in range(1000, 1030)])
        self.assertEqual(page["status"], "complete")
        self.assertTrue(page["extraction"]["board_present"])
        self.assertEqual(page["extraction"]["topic_occurrences"], 30)

    def test_missing_board_never_uses_sidebar_or_terminal(self):
        body = '<div id="ctl00_oRightMenu"><a href="/forum/topic/x/2000.aspx">Sidebar</a></div><div class="terminal"></div>'
        page = extract(self.response(body), dict(PROFILE, terminal_css=".terminal"), CUT, "synthetic missing board")
        self.assertEqual(page["observations"], [])
        self.assertEqual(page["status"], "partial")
        self.assertFalse(page["exhausted"])
        self.assertFalse(page["extraction"]["board_present"])

    def test_parser_revision_rejects_old_journal(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "journal.json"
            old = dict(config(PROFILE), adapter_version="bug-hr-topic-links-v1")
            Journal(path, scope(PROFILE), old, "manifest")
            with self.assertRaisesRegex(ValueError, "Stale"):
                Journal(path, scope(PROFILE), config(PROFILE), "manifest")

    def test_fixture_values_total_mismatch_and_identity_replay(self):
        expected = json.loads((ROOT / "fixtures/acquisition/bug-board.expected.json").read_text())
        profile = dict(PROFILE, total_css=".total::text")
        page = extract(self.response((ROOT / "fixtures/acquisition/bug-board.html").read_text()), profile, CUT, "synthetic fixture")
        rows = page["observations"]
        self.assertEqual([r["listing_id"] for r in rows], expected["listing_ids"])
        self.assertEqual([r["material"]["title"] for r in rows], expected["titles"])
        self.assertEqual(page["next_cursor"], expected["next_cursor"])
        for name in ("unique_identities", "duplicates", "displayed_total", "numeric_prices"):
            self.assertEqual(page["extraction"][name], expected[name])
        self.assertEqual(page["status"], "complete")  # page extraction, not scope completion
        batch = dict(scope=scope(PROFILE), base_revision=di.initialize()["revision"],
                     cutoff=CUT, status="partial", proof="synthetic", observations=rows)
        first = di.advance(di.initialize(), batch)
        self.assertEqual(len(first["index"]["records"]), 2)
        repeat = di.advance(first["index"], dict(batch, base_revision=first["index"]["revision"]))
        self.assertEqual(repeat["counts"]["new"], 0)
        self.assertEqual(first["index"]["revision"], repeat["index"]["revision"])
        self.assertFalse(any("price" in r["material"] for r in rows))

    def test_missing_next_malformed_rows_and_external_next_keep_valid_rows(self):
        valid = '<a href="/forum/topic/x/123.aspx">Synthetic unknown-price PC</a>'
        for trailer in ("", '<a href="/forum/topic/y/124.aspx"></a>',
                        '<a rel="next" href="https://other.invalid/">Next</a>'):
            page = extract(self.response(self.board(valid + trailer)), PROFILE, CUT, "synthetic")
            self.assertEqual(len(page["observations"]), 1)
            self.assertEqual(page["status"], "partial")
            self.assertFalse(page["exhausted"])

    def test_request_allowlist(self):
        checked_url(PROFILE, PROFILE["entry"] + "&page=2")
        for url in ("https://pc.bazos.cz/", PROFILE["entry"] + "&token=secret",
                    PROFILE["entry"].replace("sort=act", "sort=price"),
                    "https://forum.bug.hr/forum/topic/x/123.aspx"):
            with self.assertRaises(ValueError):
                checked_url(PROFILE, url)

    def test_pacing_robots_restrictions_and_retry_after(self):
        import asyncio
        from acquisition.crawl import Pace, CategorySpider
        from scrapy.exceptions import IgnoreRequest
        with tempfile.TemporaryDirectory() as temp:
            journal = Journal(Path(temp) / "journal.json", scope(PROFILE), PROFILE["ordering"], "manifest")
            spider = CategorySpider(PROFILE, journal, Mock(), Path(temp) / "output.json", 3, Path(temp) / "clock.json")
            pace = Pace(Mock(spider=spider))
            self.assertEqual(spider.custom_settings["CONCURRENT_REQUESTS"], 1)
            self.assertEqual(spider.custom_settings["DOWNLOAD_DELAY"], 15)
            robots = HtmlResponse("https://forum.bug.hr/robots.txt", body=b"User-agent: *\nAllow: /forum/board/\nCrawl-delay: 60\n", encoding="utf-8")
            with patch("acquisition.crawl.time.time", return_value=100):
                pace.process_response(Request(robots.url), robots)
            self.assertEqual(spider.interval, 60)
            self.assertEqual(journal.state["not_before"], 160)
            sleeps = []
            async def simulated_wait(delay):
                sleeps.append(delay)
            with patch("acquisition.crawl.time.time", return_value=100), patch("acquisition.crawl.asyncio.sleep", simulated_wait):
                asyncio.run(pace.process_request(Request(PROFILE["entry"])))
            self.assertEqual(sleeps, [60])
            unavailable = HtmlResponse(PROFILE["entry"], status=503, headers={"Retry-After": "120"})
            with patch("acquisition.crawl.time.time", return_value=100):
                pace.process_response(Request(PROFILE["entry"]), unavailable)
            self.assertEqual(journal.state["not_before"], 220)
            self.assertEqual(json.loads(spider.provider_state.read_text())["not_before"], 220)
            pace.process_response(Request(PROFILE["entry"]), HtmlResponse(PROFILE["entry"], status=403))
            self.assertTrue(journal.state["suspended"])
            with self.assertRaises(IgnoreRequest):
                asyncio.run(pace.process_request(Request(PROFILE["entry"])))

    def test_callback_persists_partial_rows_without_fetching_details(self):
        from acquisition.crawl import CategorySpider
        with tempfile.TemporaryDirectory() as temp:
            journal = Journal(Path(temp) / "journal.json", scope(PROFILE), PROFILE["ordering"], "manifest")
            planner = Mock(return_value={"batch": {"status": "partial"}})
            spider = CategorySpider(PROFILE, journal, planner, Path(temp) / "output.json", 3, Path(temp) / "clock.json")
            body = self.board('<a href="/forum/topic/x/123.aspx">Synthetic PC</a>')
            self.assertEqual(list(spider.parse(self.response(body), None)), [])
            restored = Journal(journal.path, scope(PROFILE), PROFILE["ordering"], "manifest")
            self.assertEqual(len(restored.state["pages"][0]["observations"]), 1)
            self.assertIsNone(restored.state["pending"])
            self.assertTrue(restored.state["errors"])


class SharedPlannerTests(unittest.TestCase):
    setUp = existing_fixtures.IncrementalLookupTests.setUp

    def journal(self, qualified=False):
        return Journal(Path(self.temp.name) / ("journal-" + str(qualified) + ".json"),
                       scope(PROFILE), dict(PROFILE["ordering"], qualified=qualified), self.m["revision"])

    def page(self, rows, cursor=None, next_cursor=None, exhausted=False, promoted=()):
        return dict(scope=scope(PROFILE), request_cursor=cursor, next_cursor=next_cursor,
                    exhausted=exhausted, status="complete", proof="synthetic page",
                    observations=rows, promoted_keys=list(promoted))

    def row(self, ident, at=CUT, title="Synthetic candidate"):
        return dict(url=f"https://forum.bug.hr/forum/topic/x/{ident}.aspx", listing_id=ident,
                    identity_proof="synthetic", retrieved_utc=at, observed_utc=None,
                    evidence="synthetic", material=dict(title=title))

    def test_failed_scope_and_unqualified_terminal_never_checkpoint(self):
        self.lookup.refresh(self.m, self.store.get, None)
        j = self.journal()
        j.fail("synthetic transport failure")
        out = plan(j, self.m, self.store.get, self.lookup, CUT)
        self.assertEqual(out["batch"]["status"], "failed")
        j.state["errors"] = []
        j.append(self.page([self.row("12")], exhausted=True))
        out = plan(j, self.m, self.store.get, self.lookup, CUT)
        self.assertEqual(out["batch"]["status"], "partial")
        result = di.advance(self.idx, out["batch"])
        self.assertIsNone(result["scope_checkpoint"]["last_complete"])

    def test_qualified_baseline_incremental_overlap_and_failure(self):
        self.lookup.refresh(self.m, self.store.get, None)
        j = self.journal(True)
        rows = [self.row("12"), self.row("10"), self.row("9")]
        j.append(self.page(rows, exhausted=True))
        out = plan(j, self.m, self.store.get, self.lookup, CUT)
        self.assertEqual(out["batch"]["status"], "complete")
        idx = di.advance(self.idx, out["batch"])["index"]
        m, _ = hs.stage(idx, run(idx, self.v, self.report), self.store.put, self.store.get, self.m, self.m["revision"])
        self.lookup.refresh(m, self.store.get, self.m["revision"])
        j = Journal(Path(self.temp.name) / "incremental.json", scope(PROFILE), j.state["binding"]["config"], m["revision"])
        promoted = di.identity(rows[0]["url"])["key"]
        j.append(self.page([rows[0], self.row("5", LATER), rows[1]], next_cursor="p2", promoted=[promoted]))
        j.append(self.page([rows[2], self.row("4", LATER)], cursor="p2", next_cursor="p3"))
        j.append(self.page([rows[2]], cursor="p3", next_cursor="p4"))
        out = plan(j, m, self.store.get, self.lookup, LATER)
        self.assertEqual(out["receipt"]["reason"], "previous_boundary_plus_clean_overlap")
        self.assertEqual(len(out["plan"]["work"]), 2)  # low opaque IDs remain new
        j.state["pages"] = j.state["pages"][:1]
        j.state["pending"] = "p2"
        j.fail("synthetic 503")
        out = plan(j, m, self.store.get, self.lookup, LATER)
        after = di.advance(idx, out["batch"])
        self.assertEqual(after["scope_checkpoint"]["last_complete"], idx["scopes"][di.scope_key(scope(PROFILE))]["last_complete"])
        self.assertEqual(after["counts"]["new"], 1)
