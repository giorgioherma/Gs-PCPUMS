import unittest
from datetime import date

from evidence import evidence
from resale import summarize
import test_resale


class PriceEvidence(unittest.TestCase):
    start, end = date(2026, 12, 1), date(2026, 12, 14)
    base = dict(test_resale.Resale.base, item_id="one", ask_eur="140")

    def calc(self, *rows):
        return evidence(rows, self.start, self.end)

    def test_priority_and_paid_parity(self):
        rows = [self.base, dict(self.base, item_id="si", origin="SI", paid_eur="90", sale_id="si")]
        old, = summarize(rows, self.start, self.end)
        r, = self.calc(*rows, *rows, *[dict(self.base, item_id=str(i), status="active",
                                          origin="SI") for i in range(50)])
        self.assertEqual((r["evidence_score"], r["strongest_n"]), (4, 1))
        self.assertEqual(r["by_country"]["SI"]["paid"]["median_eur"], old["median_eur"])
        self.assertEqual(r["EU_proxy"]["median_eur"], "100")
        self.assertEqual(r["by_country"]["SI"]["ask"]["n"], 50)

    def test_ladder(self):
        de = dict(self.base, status="active")
        si = dict(de, origin="SI", item_id="two")
        for score, rows in enumerate([[dict(de, status="sold_unknown")], [de], [de, si],
                                      [self.base, si], [dict(self.base, origin="SI")]]):
            self.assertEqual(self.calc(*rows)[0]["evidence_score"], score)

    def test_changes_cutoff_and_outcome(self):
        a = dict(self.base, status="active", observed_utc="2026-12-01T04:00Z")
        b = dict(a, ask_eur="120", observed_utc="2026-12-01T05:00Z")
        c = dict(a, item_id="two")
        r, = self.calc(b, a, b, c, dict(b, status="fetch_failed"),
                       dict(self.base, observed_utc="2026-12-15T00:00Z"))
        ask = r["by_country"]["DE"]["ask"]
        self.assertEqual((ask["min_eur"], ask["median_eur"], ask["max_eur"]), ("120", "130", "140"))
        r, = self.calc(a, self.base)
        self.assertNotIn("ask", r["by_country"]["DE"])
        for status in ("expired", "withdrawn", "unresolved"):
            self.assertEqual(self.calc(a, dict(b, status=status))[0]["evidence_score"], 0)

    def test_limits(self):
        self.assertEqual(self.calc(dict(self.base, sold="2026-11-30"))[0]["evidence_score"], 0)
        for changes in (dict(proof=""), dict(paid_eur="0"), dict(sold="2026-12-10"),
                        dict(origin="SI"), dict(paid_eur="99")):
            with self.assertRaises(ValueError):
                self.calc(self.base, dict(self.base, **changes))
        self.assertEqual(len(self.calc(self.base, dict(self.base, kind="desktop", item_id="pc"),
                                       dict(self.base, sku="other", item_id="new"))), 3)
