import unittest
from datetime import date

from partout import COSTS, scan, screen
import test_evidence

BASE = test_evidence.PriceEvidence.base


class PartOut(unittest.TestCase):
    def setUp(self):
        self.cpu = dict(BASE, origin="SI", sku="cpu", item_id="1", paid_eur="120")
        self.gpu = dict(BASE, origin="AT", sku="gpu", item_id="2", paid_eur="350")
        self.pc = dict(listing="fixture", kind="desktop", complete_at_ask=True, ask_eur="450",
                       parts=[dict(self.cpu, confirmed=True, slot="cpu"),
                              dict(self.gpu, confirmed=True, slot="gpu"),
                              dict(slot="psu", confirmed=False)])

    def run_case(self, *rows):
        return screen(self.pc, rows, date(2026, 12, 1), date(2026, 12, 14))

    def test_partial_and_costs(self):
        self.pc["costs_eur"] = {"transport": "25"}
        result = self.run_case(self.cpu, self.gpu, self.cpu)
        self.assertEqual(result["SI"]["gross_gap_eur"], -330)
        mixed = result["SI_with_EU_fallback"]
        self.assertTrue(mixed["above_ask"])
        self.assertEqual(mixed["gross_gap_eur"], 20)
        self.assertEqual(mixed["after_known_costs_eur"], -5)
        self.assertIsNone(mixed["after_all_costs_eur"])
        self.assertIsNone(mixed["lower_gap_eur"])
        self.assertTrue(mixed["provisional"])

    def test_domestic_precedence_and_exact_break_even(self):
        self.pc["costs_eur"] = dict.fromkeys(COSTS, "0")
        r = self.run_case(self.cpu, self.gpu, dict(self.gpu, origin="SI", item_id="3", paid_eur="330"))
        self.assertIsNone(r["SI_with_EU_fallback"])
        self.assertFalse(r["SI"]["above_ask"])
        self.assertEqual(r["SI"]["after_all_costs_eur"], 0)

    def test_no_guessing(self):
        result = self.run_case(dict(self.cpu, status="active"), dict(self.gpu, sku="gpu-ti"),
                               dict(self.cpu, item_id="3", kind="desktop"),
                               dict(self.gpu, item_id="4", condition="faulty"))
        self.assertIsNone(result["SI"])
        self.assertIsNone(result["SI_with_EU_fallback"])

    def test_lower_scenario(self):
        r = self.run_case(self.cpu, dict(self.cpu, item_id="4", paid_eur="160"))
        self.assertEqual(r["SI"]["lower_quartile_sum_eur"], 130)

    def test_invalid_inputs(self):
        for patch in (dict(complete_at_ask=False), dict(kind="component"),
                      dict(costs_eur={"transport": "-5"}), dict(costs_eur={"extra": 10}),
                      dict(parts=self.pc["parts"]*2)):
            with self.assertRaises(ValueError):
                screen(dict(self.pc, **patch), [], date(2026, 12, 1), date(2026, 12, 14))

    def test_batch_one_pass(self):
        dates = date(2026, 12, 1), date(2026, 12, 14)
        other = dict(self.pc, listing="other", ask_eur="500")
        a, b = scan([self.pc, self.pc, other], iter([self.cpu, self.gpu]), *dates)
        self.assertTrue(a["SI_with_EU_fallback"]["above_ask"])
        self.assertFalse(b["SI_with_EU_fallback"]["above_ask"])
        with self.assertRaises(ValueError):
            scan([self.pc, dict(self.pc, ask_eur="300")], [], *dates)
