import unittest

from lifecycle import replay
from tracking import utc

BASE = dict(item="test-item", source="fixture-a", listing_id="1",
            url="https://example.org/1", origin="SI", kind="component",
            observed_utc="2026-12-14T10:00Z", status="active",
            evidence="fixture", ask_eur="400")
CUTOFF = utc("2026-12-14T23:59Z")


def event(hour, **patch):
    return dict(BASE, observed_utc=f"2026-12-14T{hour:02}:00Z") | patch


class Lifecycle(unittest.TestCase):
    def test_retry_reorder_price_and_failure(self):
        cut = event(11, ask_eur="350")
        failed = event(12, status="fetch_failed", ask_eur="")
        r = replay([failed, cut, BASE, cut], CUTOFF)
        self.assertEqual((r["unique_items"], r["observations"]), (1, 3))
        state = r["items"][0]["sources"][0]
        self.assertEqual(state["last_success"], cut)
        self.assertEqual(state["last_attempt_status"], "fetch_failed")
        self.assertTrue(r["items"][0]["failed_refresh"])
        self.assertEqual([x["ask_eur"] for x in state["ask_history"]], ["400", "350"])
        self.assertEqual(r["followups"][0]["reason"], "fetch_failed")

    def test_expired_sold_unknown_and_late_confirmation(self):
        expired = event(11, status="expired", ask_eur="")
        unknown = event(12, status="sold_unknown", ask_eur="")
        paid = event(13, status="verified_sale", ask_eur="", paid_eur="320",
                     proof="fixture-paid", sold="2026-12-14")
        for terminal in (expired, unknown):
            r = replay([BASE, terminal, paid], utc("2026-12-14T12:30Z"))
            self.assertEqual(r["items"][0]["status"], terminal["status"])
            self.assertIsNone(r["items"][0]["verified_payment"])
            self.assertEqual(len(r["followups"]), 1)
        r = replay([paid, BASE, unknown, paid], CUTOFF)
        self.assertEqual(r["items"][0]["verified_payment"], paid)
        self.assertEqual(r["followups"], [])

    def test_alias_and_conflicts(self):
        alias = event(11, source="fixture-b", listing_id="2", url="https://example.org/2",
                      link_proof="fixture-link")
        r = replay([BASE, alias], CUTOFF)
        self.assertEqual((r["unique_items"], r["unique_source_ids"]), (1, 2))
        with self.assertRaises(ValueError):
            replay([BASE, dict(alias, link_proof="")], CUTOFF)
        with self.assertRaises(ValueError):
            replay([BASE, dict(BASE, ask_eur="1")], CUTOFF)
        with self.assertRaises(ValueError):
            replay([BASE, event(11, item="other")], CUTOFF)
        r = replay([BASE, alias, event(12, status="expired", ask_eur="")], CUTOFF)
        self.assertEqual(r["items"][0]["status"], "review_required")

    def test_activity_after_paid(self):
        paid = event(11, status="verified_sale", ask_eur="", paid_eur="320",
                     proof="fixture-paid")
        r = replay([BASE, paid, event(12), dict(paid, observed_utc="2026-12-14T13:00Z")], CUTOFF)
        self.assertEqual(r["items"][0]["status"], "review_required")
        self.assertIsNone(r["items"][0]["verified_payment"])

    def test_failure_only_and_oldest_attempt(self):
        failed = event(11, item="other", listing_id="2", status="fetch_failed", ask_eur="")
        r = replay([failed, BASE], CUTOFF)
        self.assertEqual(r["followups"][0]["item"], BASE["item"])
        self.assertIsNone(r["items"][0]["sources"][0]["last_success"])

    def test_price_unknown_and_sale_date_refined(self):
        no_ask = event(11, ask_eur="")
        r = replay([BASE, no_ask], CUTOFF)
        self.assertEqual(len(r["items"][0]["sources"][0]["ask_history"]), 1)
        self.assertEqual(r["items"][0]["sources"][0]["last_success"], no_ask)
        paid = event(12, status="verified_sale", ask_eur="", paid_eur="320",
                     proof="fixture-paid")
        dated = dict(paid, observed_utc="2026-12-14T13:00Z", sold="2026-12-14")
        r = replay([BASE, paid, dated], CUTOFF)
        self.assertEqual(r["items"][0]["verified_payment"], dated)

    def test_no_invented_payments(self):
        for patch in (dict(status="fetch_failed"), dict(paid_eur="50"),
                      dict(status="verified_sale", ask_eur="", paid_eur="50"),
                      dict(status="active", ask_eur="0"), dict(ask_eur=0)):
            with self.assertRaises(ValueError):
                replay([dict(BASE, **patch)], CUTOFF)
