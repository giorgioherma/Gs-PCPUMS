import unittest
from datetime import date

from resale import summarize


class Resale(unittest.TestCase):
    base = dict(sale_id="one", status="verified_sale", kind="component", origin="DE",
                sold="2026-12-01", observed_utc="2026-12-02T00:00Z", proof="fixture-1",
                url="https://example.org/1", paid_eur="100", sku="test-v1",
                condition="used_working", warranty="unknown", months_left="unknown",
                transfer="unknown", box="unknown", receipt="unknown", accessories="unknown",
                seller="private", basis="item")

    def calc(self, *rows):
        return summarize(rows, date(2026, 12, 1), date(2026, 12, 14))

    def test_local_precedence_and_duplicates(self):
        local = dict(self.base, sale_id="two", origin="SI", paid_eur="85")
        r, = self.calc(self.base, local, dict(local, url="https://example.org/repost"))
        self.assertEqual((r["source"], r["median_eur"], r["n"]), ("SI", "85", 1))

    def test_proxy(self):
        r, = self.calc(self.base, dict(self.base, sale_id="two", origin="AT", paid_eur="120"))
        self.assertEqual((r["source"], r["median_eur"], r["n"]), ("EU_proxy", "110", 2))

    def test_no_evidence(self):
        for change in [dict(status="listed"), dict(status="reported_sold"), dict(kind="pc"),
                       dict(origin="GB"), dict(origin="unknown"), dict(sold="2026-11-30"),
                       dict(observed_utc="2026-12-15T00:00Z")]:
            self.assertEqual(self.calc(dict(self.base, **change)), [])

    def test_separate(self):
        for change in [dict(box="no"), dict(receipt="yes"), dict(warranty="claimed"),
                       dict(condition="new_sealed"), dict(condition="new_open"),
                       dict(condition="refurbished"), dict(condition="faulty"),
                       dict(sku="test-v2"), dict(seller="business"), dict(basis="delivered"),
                       dict(accessories="complete")]:
            self.assertEqual(len(self.calc(self.base, dict(self.base, sale_id="two", **change))), 2)

    def test_remaining_warranty(self):
        row = dict(self.base, warranty="confirmed", transfer="yes", months_left="12")
        self.assertEqual(len(self.calc(row, dict(row, sale_id="two", months_left="3"))), 2)

    def test_invalid(self):
        for change in [dict(proof=""), dict(paid_eur="NaN"), dict(transfer="yes"),
                       dict(sold="2026-12-03"), dict(box="maybe"), dict(sku="unknown")]:
            with self.assertRaises(ValueError):
                self.calc(dict(self.base, **change))
        with self.assertRaises(ValueError):
            self.calc(self.base, dict(self.base, paid_eur="20"))
