import unittest
from condition_price_view import build, compare
from test_median_screening import market, CPU


class ConditionPriceViewTests(unittest.TestCase):
    def test_two_classes_and_separate_evidence(self):
        opened=dict(CPU,condition="new_open",box="yes")
        refurb=dict(CPU,condition="refurbished")
        sealed=dict(CPU,condition="new_sealed",box="yes")
        bad=dict(CPU,condition="faulty")
        view=build(market(paid=[("u","SI",100,CPU),("o","SI",120,opened),
            ("r","SI",140,refurb),("s","SI",300,sealed),("b","SI",5,bad)],
            proxies=[("p","SI",160,opened)]))
        rows={(r["valuation_condition"],r["price_type"]):r for r in view["rows"]}
        self.assertEqual(len(rows),3)
        self.assertEqual(rows["used_working","verified_paid"]["median_eur"],"120")
        self.assertEqual(rows["used_working","verified_paid"]["n"],3)
        self.assertEqual(rows["used_working","sale_associated_ask_weighted"]["median_eur"],"160")
        self.assertEqual(rows["new_sealed","verified_paid"]["median_eur"],"300")

    def test_trend_never_substitutes_sealed_or_provisional(self):
        previous=build(market(paid=[("u","SI",100,CPU)]))
        current=build(market(paid=[("s","SI",200,dict(CPU,condition="new_sealed"))],
                             proxies=[("p","SI",120,CPU)]))
        rows=compare(previous,current)
        self.assertEqual(len(rows),3)
        self.assertTrue(all(r["change_pct"] is None for r in rows))
