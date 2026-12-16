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

    def test_owner_32_to_38_positive_head_delta_shows_six_only_when_requested(self):
        old_ids = tuple("ab" + chr(97 + i // 26) + chr(97 + i % 26) + "e" for i in range(32))
        new_ids = tuple("ac" + chr(97 + i) + "de" for i in range(6))
        first = self.snap(T0, old_ids)
        later = self.snap(T1, new_ids + old_ids, prices={new_ids[0]: "195"})
        delta = probe.compare(first, later)
        self.assertEqual((delta["previous_count"], delta["current_count"]), (32, 38))
        self.assertEqual((delta["unseen_identity_count"], delta["missing_from_head_count"]), (6, 0))
        self.assertEqual((delta["unseen_before_anchor"], delta["unseen_after_anchor"]), (6, 0))
        self.assertTrue(delta["prior_nonpromoted_anchor_seen"])
        self.assertFalse(delta["shared_nonpromoted_order_changed"])
        self.assertFalse(delta["publication_verified"])
        previews = probe.candidate_previews(first, later, self.parsed(
            T1, new_ids + old_ids, prices={new_ids[0]: "195"}))
        self.assertEqual(previews["candidate_preview_total"], 6)
        self.assertEqual(len(previews["candidate_previews"]), 6)
        self.assertFalse(previews["candidate_previews_persisted"])
        for candidate in previews["candidate_previews"]:
            self.assertEqual(candidate["identity_relation"], "first_seen_before_anchor")
            self.assertFalse(candidate["original_publication_verified"])
            self.assertFalse(candidate["availability_verified"])
            self.assertTrue(candidate["url"].startswith("https://www.ss.com/"))
        self.assertEqual(previews["candidate_previews"][0]["ask"], "195")
        self.assertEqual(previews["candidate_previews"][0]["currency"], "EUR")
        self.assertIsNone(previews["candidate_previews"][1]["ask"])

    def test_candidate_previews_exclude_promoted_and_label_late_rows(self):
        old = self.snap(T0, ("abcde", "abcdf"))
        newer = self.snap(T1, ("abcdg", "abcde", "abcdf", "abcdh"),
                          promos=("abcdg",))
        output = probe.candidate_previews(
            old, newer, self.parsed(T1, ("abcdg", "abcde", "abcdf", "abcdh"),
                                    promos=("abcdg",)))
        self.assertEqual(output["candidate_preview_total"], 2)
        self.assertEqual(output["candidate_preview_promoted_count"], 1)
        self.assertTrue(output["candidate_previews"][0]["promoted_on_head"])
        self.assertTrue(output["candidate_previews"][0]["screening_candidate"])
        self.assertEqual(output["candidate_previews"][1]["identity_relation"],
                         "first_seen_after_anchor_or_reordered")
        no_old_anchor = self.snap(T1, ("abcdg",))
        output = probe.candidate_previews(
            old, no_old_anchor, self.parsed(T1, ("abcdg",)))
        self.assertEqual(output["candidate_previews"][0]["identity_relation"],
                         "prior_anchor_missing")

    def test_preview_identity_mismatch_fails_and_caps_output(self):
        old = self.snap(T0, ("abcde",))
        fresh = tuple("ad" + chr(97 + i) + "de" for i in range(26))
        newer = self.snap(T1, fresh + ("abcde",))
        result = probe.candidate_previews(
            old, newer, self.parsed(T1, fresh + ("abcde",)))
        self.assertEqual(result["candidate_preview_total"], 26)
        self.assertEqual(len(result["candidate_previews"]), 26)
        self.assertFalse(result["candidate_preview_truncated"])
        capped = probe.candidate_previews(old, newer, self.parsed(T1, fresh + ("abcde",)), limit=25)
        self.assertEqual(len(capped["candidate_previews"]), 25)
        self.assertTrue(capped["candidate_preview_truncated"])
        with self.assertRaises(ValueError):
            probe.candidate_previews(old, newer, self.parsed(T1, ("abcde",) + fresh))
        with self.assertRaises(ValueError):
            probe.candidate_previews(old, newer, self.parsed(T1, fresh + ("abcde",)), limit=0)

    def test_opt_in_stdout_links_never_stored_in_state_or_receipt(self):
        from datetime import datetime
        class FakeClock(datetime):
            times = [datetime.fromisoformat(T0.replace("Z", "+00:00")),
                     datetime.fromisoformat(T1.replace("Z", "+00:00"))]
            @classmethod
            def now(cls, tz=None):
                return cls.times.pop(0)
        with tempfile.TemporaryDirectory() as td:
            state = Path(td)
            ids = [("abcde",), ("abcdg", "abcde")]
            def parse_mock(plan, body, stamp, proof):
                return self.parsed(stamp, ids.pop(0), prices={"abcdg": "180"})
            with mock.patch.object(probe, "datetime", FakeClock), \
                 mock.patch.object(probe, "_fetch", return_value=b"synthetic response"), \
                 mock.patch.object(dispatch, "parse", side_effect=parse_mock):
                first = probe.execute("ss-com", state, include_candidates=True)
                latest = probe.execute("ss-com", state, include_candidates=True)
            self.assertTrue(first["initial_head_only"])
            self.assertEqual(first["candidate_preview_total"], 1)
            self.assertEqual(first["candidate_previews"][0]["identity_relation"], "initial_head_first_sighting")
            self.assertEqual(latest["candidate_preview_total"], 1)
            self.assertEqual(latest["first_seen_identity_count"], 1)
            self.assertEqual(latest["discovery_candidates_count"], 1)
            self.assertEqual(latest["candidate_previews"][0]["ask"], "180")
            for path in state.rglob("*.json"):
                content = path.read_text(encoding="utf-8")
                self.assertNotIn("www.ss.com/msg/", content)
                self.assertNotIn("GPU abcdg", content)
                self.assertNotIn("candidate_previews", content)

    def test_persistent_history_reappearance_is_not_duplicate_candidate(self):
        initial = probe.attach_seen_history(None, self.snap(T0, ("abcde", "abcdf")))
        missing = probe.attach_seen_history(initial, self.snap(T1, ("abcde",)))
        self.assertEqual(probe.compare(initial, missing)["first_seen_identity_count"], 0)
        third_stamp = "2026-12-16T10:00:00Z"
        returned = probe.attach_seen_history(missing, self.snap(third_stamp, ("abcdf", "abcde")))
        difference = probe.compare(missing, returned)
        self.assertEqual(difference["unseen_identity_count"], 0)
        self.assertEqual(difference["first_seen_identity_count"], 0)
        self.assertEqual(difference["new_to_latest_head_count"], 1)
        self.assertEqual(difference["reappeared_identity_count"], 1)
        preview = probe.candidate_previews(
            missing, returned, self.parsed(third_stamp, ("abcdf", "abcde")))
        self.assertEqual(preview["candidate_preview_total"], 0)
        self.assertEqual(len(returned["seen_identity_sha256"]), 2)

    def test_first_seen_promoted_and_below_anchor_both_eligible(self):
        initial = probe.attach_seen_history(None, self.snap(T0, ("abcde", "abcdf")))
        updated = probe.attach_seen_history(initial, self.snap(
            T1, ("abcdg", "abcde", "abcdh", "abcdf"), promos=("abcdg",)))
        out = probe.compare(initial, updated)
        self.assertEqual(out["first_seen_identity_count"], 2)
        self.assertEqual(out["promoted_first_seen_count"], 1)
        self.assertEqual(out["unseen_after_anchor"], 1)
        previews = probe.candidate_previews(initial, updated, self.parsed(
            T1, ("abcdg", "abcde", "abcdh", "abcdf"), promos=("abcdg",)))
        self.assertEqual(previews["candidate_preview_total"], 2)
        self.assertEqual(previews["candidate_preview_promoted_count"], 1)
        self.assertEqual(previews["candidate_previews"][0]["identity_relation"],
                         "first_seen_before_anchor")
        self.assertEqual(previews["candidate_previews"][1]["identity_relation"],
                         "first_seen_after_anchor_or_reordered")
        self.assertTrue(all(x["screening_candidate"] for x in previews["candidate_previews"]))
        self.assertTrue(all(not x["original_publication_verified"] for x in previews["candidate_previews"]))

    def test_invalid_or_truncated_seen_history_fails_closed(self):
        old = probe.attach_seen_history(None, self.snap(T0))
        missing = probe.attach_seen_history(old, self.snap(T1, ("abcde",)))
        missing["seen_identity_sha256"] = []
        with self.assertRaises(ValueError):
            probe.compare(old, missing)
        with self.assertRaises(ValueError):
            probe.candidate_previews(old, missing, self.parsed(T1, ("abcde",)))
        bad = probe.attach_seen_history(None, self.snap(T0))
        bad["seen_identity_sha256"] = ["this-is-not-a-digest"]
        with self.assertRaises(ValueError):
            probe.known_identities(bad)

    def test_legacy_snapshot_without_seen_history_upgrades(self):
        old = self.snap(T0, ("abcde",))
        self.assertNotIn("seen_identity_sha256", old)
        new = probe.attach_seen_history(old, self.snap(T1, ("abcdg", "abcde")))
        self.assertEqual(probe.compare(old, new)["first_seen_identity_count"], 1)
        self.assertEqual(len(new["seen_identity_sha256"]), 2)

    def test_first_probe_head_all_initial_identities_reach_filters(self):
        initial = probe.attach_seen_history(None, self.snap(T0, ("abcde", "abcdf")))
        out = probe.candidate_previews(None, initial, self.parsed(T0, ("abcde", "abcdf")))
        self.assertEqual(out["candidate_preview_total"], 2)
        self.assertFalse(out["candidate_preview_truncated"])
        self.assertEqual([x["identity_relation"] for x in out["candidate_previews"]],
                         ["initial_head_first_sighting"] * 2)

    def test_no_redirect_follow(self):
        h = probe._NoRedirect()
        self.assertIsNone(h.redirect_request(None, None, 301, "Moved", {}, "https://example.test/"))


if __name__ == "__main__":
    unittest.main()
