import copy
import unittest

from scanners import digest, verify
from test_scanners import event, selection, publish, screen, candidate


def timed(e, source_at=None):
    return dict(e, source_observed_utc=source_at or e["observed_utc"], source_time_proof="fixture")


def marker(item, country="SI", at="2026-12-03T10:00Z", price=None, **extra):
    e = event(item, country, "sold_unknown", at=at, **extra)
    if price is not None:
        e.update(sold_displayed_ask_eur=price, sold_displayed_ask_proof="fixture")
    return timed(e)


class SoldPrices(unittest.TestCase):
    def test_last_cut_and_displayed_separate_from_paid_and_active(self):
        a = timed(event("a", price="400"))
        cut = timed(event("a", at="2026-12-02T10:00Z", price="320"))
        m = marker("a", price="330")
        target = marker("b", "HR", price="300")
        paid = event("p", "SI", "verified_sale", price="280")
        v = publish([a, cut, m, target, paid, m], [
            selection("a"), selection("b", "sale_research"), selection("p", "sale_research")])
        p = v["sold_associated"]
        self.assertEqual(len(p["rows"]), 3)
        stats = {(s["origin"], s["series"]): s for s in p["series"]}
        self.assertEqual(stats["SI", "pre_marker_ask"]["median_eur"], "320")
        self.assertEqual(stats["SI", "marker_displayed_ask"]["median_eur"], "330")
        self.assertEqual(stats["HR", "marker_displayed_ask"]["median_eur"], "300")
        r, = v["references"]
        self.assertEqual(r["by_country"]["SI"]["paid"]["median_eur"], "280")
        self.assertNotIn("ask", r["by_country"]["SI"])
        self.assertNotIn("HR", r["market_activity"])
        self.assertEqual(r["market_activity"]["SI"]["sold_unknown"], 1)
        self.assertEqual(v, publish([paid, target, m, cut, a], [
            selection("p", "sale_research"), selection("b", "sale_research"), selection("a")]))
        verify(v)

    def test_cache_order_unknown_missing_latest_price_and_legacy_display(self):
        for a, m in [
            (event("a", price="100"), marker("a")),
            (timed(event("a", price="100")), timed(marker("a"), "2026-11-30T10:00Z")),
        ]:
            v = publish([a, m], [selection("a")])
            self.assertEqual(v["sold_associated"]["rows"], [])
        a = timed(event("a", price="100"))
        cut = timed(event("a", at="2026-12-02T10:00Z", price=""))
        m = marker("a", snapshot_ask_eur="100")
        self.assertEqual(publish([a, cut, m], [selection("a")])["sold_associated"]["rows"], [])

    def test_pending_origin_bundle_and_reactivation_not_proxy(self):
        m = marker("a", price="100")
        for rows, sel in [
            ([m], [selection("a", "sale_research", admitted=False)]),
            ([m], []),
            ([dict(m, origin="unknown")], [selection("a", "sale_research")]),
            ([dict(m, kind="bundle")], [selection("a", "sale_research")]),
            ([m, event("a", at="2026-12-04T10:00Z")], [selection("a")]),
            ([m, event("a", at="2026-12-04T10:00Z"), marker("a", at="2026-12-05T10:00Z", price="100")], [selection("a")]),
            ([m, event("a", status="fetch_failed", at="2026-12-04T10:00Z")], [selection("a")]),
        ]:
            v = publish(rows, sel)
            self.assertEqual(v["sold_associated"]["rows"], [])
            self.assertTrue(v["sold_associated"]["gaps"])
            self.assertEqual(v["sale_tracking"]["items"][0]["first_marker_observed_utc"], m["observed_utc"])

    def test_alias_dedup_and_conflict(self):
        m = marker("a", price="100")
        alias = dict(m, source="second", listing_id="alias", link_proof="fixture")
        sel = [selection("a", "sale_research")]
        v = publish([m, alias, m], sel)
        self.assertEqual(v["sold_associated"]["series"][0]["n"], 1)
        self.assertEqual(publish([m, dict(alias, sold_displayed_ask_eur="120")], sel)["sold_associated"]["rows"], [])
        self.assertEqual(publish([m, dict(alias, match=dict(m["match"], sku="different"))], sel)["sold_associated"]["rows"], [])

    def test_window_repeats_and_no_future(self):
        early = marker("a", at="2026-11-30T10:00Z", price="100")
        later = marker("a", at="2026-12-03T10:00Z", price="100")
        future = marker("b", at="2026-12-15T10:00Z", price="100")
        v = publish([early, later, future], [selection("a", "sale_research")])
        self.assertEqual(v["sold_associated"]["rows"], [])
        self.assertEqual(len(v["sale_tracking"]["items"]), 1)

    def test_verifier_and_no_opportunity_price_promotion(self):
        v = publish([marker("a", price="100")], [selection("a", "sale_research")])
        self.assertEqual(v["references"], [])
        corrupt = copy.deepcopy(v)
        corrupt["sold_associated"]["series"][0]["median_eur"] = "500"
        corrupt["revision"] = digest({k: x for k, x in corrupt.items() if k != "revision"})
        with self.assertRaises(ValueError):
            verify(corrupt)
        lead = event("lead", price="10")
        r, = screen(v, [lead], [candidate("lead")])["candidates"]
        self.assertFalse(r["positive_spread_review"])


    def test_source_dispute_cannot_be_hidden_by_alias(self):
        m = marker("a", price="100")
        changed = marker("a", at="2026-12-04T10:00Z", price="120")
        alias = dict(m, source="second", listing_id="alias", link_proof="fixture")
        v = publish([m, changed, alias], [selection("a", "sale_research")])
        self.assertEqual(v["sold_associated"]["rows"], [])
        self.assertTrue(any("conflicting" in g["reason"] for g in v["sold_associated"]["gaps"]))

    def test_exact_cohorts_and_risk_remain_separate(self):
        m = marker("a", price="100")
        faulty = marker("b", price="40", match=dict(m["match"], condition="faulty"))
        croatia = marker("c", "HR", price="80")
        risk = dict(flags={"extreme_price": "fixture"})
        v = publish([m, faulty, croatia], [selection("a", "sale_research", risk=risk),
                    selection("b", "sale_research"), selection("c", "sale_research")])
        stats = {(s["origin"], s["condition"]): s["median_eur"] for s in v["sold_associated"]["series"]}
        self.assertEqual(stats, {("SI", m["match"]["condition"]): "100", ("SI", "faulty"): "40",
                                ("HR", m["match"]["condition"]): "80"})
        self.assertEqual(v["risk_summary"]["flagged_sold_associated_items"], ["a"])
        corrupt = copy.deepcopy(v)
        corrupt["sale_tracking"]["items"][0]["observed_status"] = "active"
        corrupt["revision"] = digest({k: x for k, x in corrupt.items() if k != "revision"})
        with self.assertRaises(ValueError):
            verify(corrupt)
