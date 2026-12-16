"""Deterministic tests of one-shot head diagnostics. No HTTP requests."""
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import acquisition_dispatch as dispatch
import acquisition_head_probe as probe
import discovery_index as di

T0 = "2026-12-16T08:00:00Z"
T1 = "2026-12-16T09:00:00Z"
URL = "https://www.ss.com/msg/lv/electronics/computers/completing-pc/video/{}.html"
SHA = "a" * 64


class HeadProbeTests(unittest.TestCase):
    def setUp(self):
        self.plan = dispatch.prepare("ss-com")

    def parsed(self, stamp, ids=("abcde", "abcdf"), prices=None, promos=()):
        prices = prices or {}
        rows = []
        for name in ids:
            mat = {"title": "GPU " + name, "category_hint": "misc-components"}
            if name in prices:
                mat.update(price=prices[name], currency="EUR")
            rows.append({"url": URL.format(name), "listing_id": None,
                         "identity_proof": None, "retrieved_utc": stamp,
                         "material": mat})
        promoted = [di.identity(URL.format(name))["key"] for name in promos]
        return {"source": "ss-com", "enabled": False, "ordering_qualified": False,
                "pages": [{"scope": self.plan["scope"], "status": "partial",
                           "exhausted": False, "promoted_keys": promoted, "observations": rows}]}

    def snap(self, stamp, ids=("abcde", "abcdf"), prices=None, promos=()):
        return probe.snapshot(self.plan, self.parsed(stamp, ids, prices, promos), stamp, SHA)

    def test_repeat_is_not_proof_of_new_publication(self):
        first = self.snap(T0, prices={"abcde": "200"})
        next_ = self.snap(T1, prices={"abcde": "200"})
        diff = probe.compare(first, next_)
        self.assertEqual(diff["unseen_identity_count"], 0)
        self.assertEqual(diff["material_changed_count"], 0)
        self.assertFalse(diff["publication_verified"])
        self.assertFalse(diff["ordering_qualified"])
        self.assertFalse(diff["sale_or_exit_inferred"])
        self.assertNotIn("GPU", str(first))
        self.assertNotIn(URL.format("abcde"), str(first))

    def test_promotion_and_late_item_not_silent_newest(self):
        first = self.snap(T0, ("abcde", "abcdf"))
        later = self.snap(T1, ("abcde", "abcdf", "abcdg"), promos=("abcde",))
        diff = probe.compare(first, later)
        self.assertEqual(diff["unseen_identity_count"], 1)
        self.assertTrue(diff["late_or_reordered_candidates"])
        self.assertEqual(diff["unseen_after_anchor"], 1)
        self.assertEqual(diff["promoted_in_current_count"], 1)

    def test_missing_price_is_withheld_not_reused(self):
        first = self.snap(T0, prices={"abcde": "200"})
        later = self.snap(T1, prices={})
        diff = probe.compare(first, later)
        self.assertEqual(diff["price_became_unverified_count"], 1)
        self.assertEqual(diff["price_changed_count"], 0)
        self.assertFalse(diff["sale_or_exit_inferred"])

    def test_price_change_cannot_claim_profit(self):
        first = self.snap(T0, prices={"abcde": "200"})
        later = self.snap(T1, prices={"abcde": "190"})
        diff = probe.compare(first, later)
        self.assertEqual(diff["price_changed_count"], 1)
        self.assertEqual(diff["material_changed_count"], 1)
        self.assertNotIn("net_profit", diff)

    def test_identity_removed_from_current_head_is_not_a_sale(self):
        first = self.snap(T0)
        later = self.snap(T1, ("abcde",))
        diff = probe.compare(first, later)
        self.assertEqual(diff["missing_from_head_count"], 1)
        self.assertFalse(diff["sale_or_exit_inferred"])

    def test_reject_incompatible_scope_and_stale_timestamp(self):
        first = self.snap(T0)
        later = self.snap(T1)
        later["scope_sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            probe.compare(first, later)
        with self.assertRaises(ValueError):
            probe.compare(first, first)

    def test_zero_page_and_duplicate_do_not_create_state(self):
        with self.assertRaises(ValueError):
            probe.snapshot(self.plan, self.parsed(T0, ()), T0, SHA)
        with self.assertRaises(ValueError):
            probe.snapshot(self.plan, self.parsed(T0, ("abcde", "abcde")), T0, SHA)

    def test_disabled_or_malformed_state_fails_closed_before_request(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)
            (path / "ss-com.json").write_text('{"schema":"invalid","source":"ss-com"}')
            with mock.patch.object(probe, "_fetch", side_effect=AssertionError("network attempted")):
                with self.assertRaises(ValueError):
                    probe.execute("ss-com", path)

    def test_live_error_does_not_replace_valid_head(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)
            saved = self.snap(T0)
            probe._write_atomic(path / "ss-com.json", saved)
            before = (path / "ss-com.json").read_bytes()
            with mock.patch.object(probe, "_fetch", side_effect=probe.ProbeFailure("robots", "http_error", 403)):
                with self.assertRaises(probe.ProbeFailure):
                    probe.execute("ss-com", path)
            self.assertEqual((path / "ss-com.json").read_bytes(), before)

    def test_two_manual_invocations_keep_scope_and_detect_price_delta(self):
        from datetime import datetime
        class FakeClock(datetime):
            times = [datetime.fromisoformat(T0.replace("Z", "+00:00")),
                     datetime.fromisoformat(T1.replace("Z", "+00:00"))]
            @classmethod
            def now(cls, tz=None):
                return cls.times.pop(0)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)
            with mock.patch.object(probe, "datetime", FakeClock), \
                 mock.patch.object(probe, "_fetch", return_value=b"synthetic head"), \
                 mock.patch.object(dispatch, "parse", side_effect=lambda plan, body, stamp, proof: self.parsed(
                     stamp, prices={"abcde": "200" if stamp == T0 else "190"})):
                first = probe.execute("ss-com", path)
                self.assertTrue(first["initial_head_only"])
                next_ = probe.execute("ss-com", path)
            self.assertEqual(next_["price_changed_count"], 1)
            self.assertEqual(next_["unseen_identity_count"], 0)
            self.assertFalse(next_["ordering_qualified"])
            self.assertEqual(len(list((path / "receipts").glob("*.json"))), 2)
            self.assertNotIn("GPU", (path / "ss-com.json").read_text())

    def test_robots_disallow_stops_before_category(self):
        robots = b"User-agent: *\nDisallow: /lv/electronics/\n"
        with mock.patch.object(probe.request, "build_opener", return_value=object()), \
             mock.patch.object(probe, "_download", return_value=(robots, "text/plain")) as fetch, \
             mock.patch.object(probe.time, "sleep") as sleep:
            with self.assertRaises(probe.ProbeFailure) as caught:
                probe._fetch(self.plan)
        self.assertEqual(caught.exception.stage, "robots")
        self.assertEqual(caught.exception.kind, "source_disallows_this_route")
        self.assertEqual(fetch.call_count, 1)
        sleep.assert_not_called()

    def test_robots_404_is_distinct_from_denial(self):
        responses = [probe.ProbeFailure("robots", "http_error", 404), (b"<html></html>", "text/html")]
        with mock.patch.object(probe.request, "build_opener", return_value=object()), \
             mock.patch.object(probe, "_download", side_effect=responses) as fetch, \
             mock.patch.object(probe.time, "sleep") as sleep:
            self.assertEqual(probe._fetch(self.plan), b"<html></html>")
        self.assertEqual(fetch.call_count, 2)
        sleep.assert_called_once()

    def test_no_redirect_follow(self):
        h = probe._NoRedirect()
        self.assertIsNone(h.redirect_request(None, None, 301, "Moved", {}, "https://example.test/"))


if __name__ == "__main__":
    unittest.main()
