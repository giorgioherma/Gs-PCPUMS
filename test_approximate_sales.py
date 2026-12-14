"""Synthetic lifecycle and actual scanner integration regressions."""
import copy
import json
import unittest

from deal_history import update
from exits import COSTS
from scanners import digest, verify
from test_scanners import event, selection, publish, screen, candidate
from test_sold_prices import timed, marker
from test_triage_integration import lead, document, review
from triage import triage


def active(item, price="300", country="SI", at="2026-12-01T10:00Z", **extra):
    return timed(event(item, country, price=price, at=at, expected_expiry_utc="2027-01-30T10:00Z",
                       expiry_proof="fixture cycle expiry", **extra))


def removed(item, country="SI", at="2026-12-04T10:00Z", **extra):
    return timed(event(item, country, "unresolved", at=at, removal_evidence="fixture explicit inactive page", **extra))


def selected(*items):
    return [selection(item, "sale_research") for item in items]


class ApproximateSales(unittest.TestCase):
    def test_weighted_proxy_and_one_item_two_marker_prices(self):
        a = timed(event("sold", price="300"))
        m = marker("sold", price="320")
        strong = active("strong", "280", reservation_proof="fixture reserved")
        weak = active("moderate", "340")
        rows = [a, m, strong, removed("strong"), weak, removed("moderate"),
                event("paid", status="verified_sale", price="260")]
        v = publish(rows, selected("sold", "strong", "moderate", "paid"))
        approximation = v["approximate_sales"]
        self.assertEqual(len(approximation["rows"]), 3)
        r, = approximation["references"]
        self.assertEqual(r["n"], 3)
        self.assertEqual(r["weighted_median_eur"], "300")
        self.assertEqual(r["evidence_weight_total"], 9)
        self.assertEqual(r["tier_counts"], {"reported_sold": 1, "strong_early_removal": 1, "early_removal": 1})
        self.assertEqual(v["references"][0]["by_country"]["SI"]["paid"]["median_eur"], "260")
        self.assertEqual(v, publish(list(reversed(rows)) + [m], selected("moderate", "paid", "strong", "sold")))
        verify(v)

    def test_cut_and_fresh_direct_observation(self):
        first = active("a", "350", posted_utc="2026-11-30T10:00Z", posting_proof="fixture posted")
        last = active("a", "300", at="2026-12-02T10:00Z", posted_utc="2026-11-30T10:00Z", posting_proof="fixture posted")
        rem = removed("a")
        for e in (first, last, rem):
            e.pop("source_observed_utc")
            e.pop("source_time_proof")
            e["live_status_proof"] = "fixture fresh direct check"
        v = publish([first, last, rem], selected("a"))
        p, = v["approximate_sales"]["predictions"]
        self.assertEqual(p["tier"], "strong_early_removal")
        self.assertIn("observed_price_cut", p["supporting_clues"])
        self.assertEqual(p["age_at_removal_seconds"], 4*86400)
        self.assertEqual(p["disappearance_interval_seconds"], 2*86400)

    def test_weak_expiry_unknown_chronology_failure_and_relist(self):
        a = active("a")
        r = removed("a")
        expired = event("a", status="expired", at=r["observed_utc"])
        uncertain = event("a", status="unresolved", at=r["observed_utc"], removal_evidence="fixture")
        failure = event("a", status="fetch_failed", at="2026-12-05T10:00Z")
        relist = active("a", at="2026-12-05T10:00Z")
        for history in ([a, expired], [a, uncertain], [a, r, failure], [a, r, relist],
                        [a, r, relist, removed("a", at="2026-12-06T10:00Z")],
                        [dict(a, expected_expiry_utc="2026-12-03T10:00Z"), r],
                        [a, dict(r, moderation_proof="fixture")],
                        [a, timed(r, "2026-11-30T10:00Z")],
                        [a, dict(r, expected_expiry_utc="2027-02-01T10:00Z")]):
            v = publish(history, selected("a"))
            self.assertEqual(v["approximate_sales"]["rows"], [])
            self.assertEqual(v["approximate_sales"]["predictions"], [])
            verify(v)

    def test_missing_price_or_unadmitted_keeps_prediction(self):
        for a, s in [(active("a", ""), selected("a")),
                     (active("a"), [selection("a", "sale_research", admitted=False)])]:
            v = publish([a, removed("a")], s)
            self.assertEqual(len(v["approximate_sales"]["predictions"]), 1)
            self.assertEqual(v["approximate_sales"]["references"], [])
            self.assertTrue(v["approximate_sales"]["gaps"])

    def test_crosspost_conflict_and_reactivation(self):
        a, r = active("a"), removed("a")
        alias = dict(a, source="other", listing_id="alias", link_proof="fixture", ask_eur="400")
        alias_r = dict(r, source="other", listing_id="alias")
        v = publish([a, r, alias, alias_r], selected("a"))
        self.assertEqual(v["approximate_sales"]["rows"], [])
        alias["ask_eur"] = "300"
        v = publish([a, r, alias, alias_r], selected("a"))
        self.assertEqual(v["approximate_sales"]["references"][0]["n"], 1)
        v = publish([a, r, alias], selected("a"))
        self.assertEqual(v["approximate_sales"]["rows"], [])

    def test_country_condition_tamper_and_legacy(self):
        a = active("a", country="HR")
        b = active("b", match=dict(a["match"], condition="faulty"))
        rem_b = removed("b", match=b["match"])
        v = publish([a, removed("a", "HR"), b, rem_b], selected("a", "b"))
        self.assertEqual({(r["origin"], r["condition"]) for r in v["approximate_sales"]["references"]},
                         {("HR", a["match"]["condition"]), ("SI", "faulty")})
        old = copy.deepcopy(v)
        old.pop("approximate_sales")
        old["revision"] = digest({k:x for k,x in old.items() if k != "revision"})
        verify(old)
        broken = copy.deepcopy(v)
        broken["approximate_sales"]["references"][0]["weighted_median_eur"] = "9999"
        broken["revision"] = digest({k:x for k,x in broken.items() if k != "revision"})
        with self.assertRaises(ValueError):
            verify(broken)

    def test_provisional_route_and_triage_and_history_not_paid(self):
        v = publish([active("a", "300", "HR"), removed("a", "HR")], selected("a"))
        c = candidate("lead")
        c["routes"][0]["destination_terms"] = {"HR": dict(access="feasible", proof="fixture",
                                                             costs_eur=dict.fromkeys(COSTS, "0"))}
        report = screen(v, [event("lead", price="100")], [c])
        r, = report["candidates"]
        d = r["routes"]["component"]["destinations"]["HR"]
        self.assertIsNone(d["estimated_net_eur"])
        self.assertIsNone(d["paid"])
        self.assertEqual(d["approximate_context"]["provisional_net_eur"], "200")
        self.assertTrue(r["approximate_spread_review"])
        self.assertFalse(r["positive_spread_review"])
        self.assertEqual(report["approximate_listing_ids"], ["lead"])
        t = triage(document(v, lead(price="100")), v)
        self.assertEqual(t["detail_queue"], ["lead"])
        self.assertEqual(t["decisions"][0]["markers"][0]["highest_supported_receipts_eur"], "300")
        h = update(json.loads(json.dumps(report, default=str)))["history"]
        self.assertEqual(h["records"][0]["routes"]["component"]["destinations"]["HR"]["approximate_context"]["provisional_net_eur"], "200")

    def test_self_exclusion_and_paid_precedence(self):
        v = publish([active("a", "300"), removed("a"), event("paid", status="verified_sale", price="80")],
                    selected("a", "paid"))
        report = screen(v, [event("a", price="100")], [candidate("a")])
        r, = report["candidates"]
        self.assertNotIn("approximate_context", r["routes"]["component"]["destinations"]["SI"])
        self.assertEqual(report["approximate_listing_ids"], [])
        other, = screen(v, [event("lead", price="100")], [candidate("lead")])["candidates"]
        d = other["routes"]["component"]["destinations"]["SI"]
        self.assertEqual(d["paid"]["subtotal_eur"], 80)
        self.assertFalse(d["approximate_context"]["uses_proxy"])
        t = triage(document(v, lead(price="100", economic_review=review("SI"))), v)
        self.assertEqual(t["detail_queue"], ["lead"])  # proxy prevents premature economic deferral
        alias = lead("renamed", price="100", listing_id="a", economic_review=review("SI"))
        tr = triage(document(v, alias), v)
        self.assertNotIn("approximate_sale_context", tr["decisions"][0]["markers"][0]["priced_units"][0])
