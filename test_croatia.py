import unittest
from datetime import date

from evidence import evidence
from resale import summarize
from tracking import weekly_sales
from partout import screen

START, END = date(2026, 12, 1), date(2026, 12, 14)
DE = dict(sale_id="de", item_id="de", status="verified_sale", kind="component",
          origin="DE", sold="2026-12-01", observed_utc="2026-12-02T00:00Z",
          proof="fixture", url="https://example.org/1", paid_eur="100", ask_eur="140",
          sku="test-v1", condition="used_working", warranty="unknown",
          months_left="unknown", transfer="unknown", box="unknown", receipt="unknown",
          accessories="unknown", seller="private", basis="item")
HR = dict(DE, item_id="hr", sale_id="hr", origin="HR", paid_eur="80")
SI = dict(DE, item_id="si", sale_id="si", origin="SI", paid_eur="90")


class CroatianReference(unittest.TestCase):
    def test_reference_priority(self):
        for rows, source, value in (([DE], "EU_proxy", "100"),
                                    ([DE, HR], "HR_proxy", "80"),
                                    ([DE, HR, SI], "SI", "90")):
            r, = summarize(rows, START, END)
            e, = evidence(rows, START, END)
            self.assertEqual((r["source"], r["median_eur"]), (source, value))
            self.assertEqual((e["preferred_paid_source"], e["preferred_paid"]["median_eur"]),
                             (source, value))
        self.assertEqual(e["HR_proxy"]["median_eur"], "80")
        self.assertEqual(e["EU_proxy"]["median_eur"], "90")
        self.assertEqual(e["evidence_score"], 4)

    def test_asks_never_replace_paid(self):
        hr_ask = dict(HR, status="active", paid_eur="", ask_eur="80")
        e, = evidence([DE, hr_ask], START, END)
        self.assertEqual(e["preferred_paid_source"], "EU_proxy")

    def test_partout_uses_hr_not_pool(self):
        pc = dict(listing="fixture", kind="desktop", complete_at_ask=True, ask_eur="70",
                  parts=[dict(DE, confirmed=True, slot="gpu")])
        r = screen(pc, [DE, HR], START, END)
        self.assertEqual(r["SI_with_EU_fallback"]["gross_gap_eur"], 10)
        self.assertEqual(r["parts"][0]["reference_source"], "HR_proxy")

    def test_weekly_selected_origins_not_unselected_countries(self):
        hr1 = dict(HR, sold="2026-12-01", observed_utc="2026-12-02T00:00Z")
        hr2 = dict(HR, sale_id="hr2", sold="2026-12-08", observed_utc="2026-12-09T00:00Z",
                   paid_eur="90")
        de2 = dict(DE, sold="2026-12-08", observed_utc="2026-12-09T00:00Z")
        r, = weekly_sales([hr1, hr2, de2], "2026-11-30", "2026-12-07")
        self.assertEqual(r["vs_previous"]["eur"], "10")
        self.assertEqual(r["selected_origins"], ["HR"])
        r, = weekly_sales([hr1, de2], "2026-11-30", "2026-12-07")
        self.assertIsNone(r["vs_previous"])

    def test_geographic_relevance_ladder(self):
        rows = [DE, HR, SI]
        asks = [dict(r, item_id=r['item_id'] + '-ask', status='active', paid_eur='') for r in rows]
        e, = evidence(rows + asks, START, END)
        for origin, paid, ask in [('SI', 6, 3), ('HR', 5, 2), ('DE', 4, 1)]:
            self.assertEqual(e['by_country'][origin]['paid']['reference_relevance'], paid)
            self.assertEqual(e['by_country'][origin]['ask']['reference_relevance'], ask)
            r, = summarize([next(row for row in rows if row['origin'] == origin)], START, END)
            self.assertEqual(r['reference_relevance'], paid)
        self.assertEqual(e['reference_relevance'], 6)
        self.assertEqual(e['evidence_score'], 4)
        e, = evidence([DE, asks[1]], START, END)
        self.assertEqual(e['reference_relevance'], 4)
        self.assertEqual(e['preferred_paid_source'], 'EU_proxy')
        e, = evidence([dict(HR, status='sold_unknown', paid_eur='')], START, END)
        self.assertEqual(e['reference_relevance'], 0)
        self.assertEqual(e['evidence_score'], 0)
