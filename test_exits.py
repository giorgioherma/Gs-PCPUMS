import unittest
from decimal import Decimal

from exits import COSTS, screen
from partout import screen as part_screen
from test_croatia import DE, HR, SI, START, END


class MarketExits(unittest.TestCase):
    def candidate(self, **patch):
        return dict(listing='fixture', outlay_eur='95',
                    units=[dict(DE, confirmed=True, slot='gpu')]) | patch

    def run_case(self, rows, **patch):
        return screen(self.candidate(**patch), rows, START, END)['destination_markets']

    def test_foreign_positive_even_with_local_payment(self):
        r = self.run_case([SI, HR, DE])
        self.assertFalse(r['SI']['review_candidate'])
        self.assertFalse(r['HR']['review_candidate'])
        self.assertTrue(r['DE']['review_candidate'])
        self.assertEqual(r['DE']['paid']['gross_gap_eur'], 5)
        self.assertIsNone(r['DE']['estimated_net_eur'])
        self.assertNotIn('reference_relevance', r['DE']['paid']['priced_slots']['gpu'])
        self.assertTrue(self.run_case([DE])['DE']['review_candidate'])

    def test_route_costs_not_transferred(self):
        terms = {'DE': dict(access='feasible', proof='fixture', costs_eur=dict.fromkeys(COSTS, '0')),
                 'HR': dict(costs_eur={'packing_delivery':'20'})}
        r = self.run_case([DE, HR, SI], destination_terms=terms)
        self.assertEqual(r['DE']['estimated_net_eur'], 5)
        self.assertEqual(r['HR']['known_costs_eur'], 20)
        self.assertTrue(r['SI']['missing_costs'])
        self.assertIsNone(r['SI']['estimated_net_eur'])
        terms['DE']['costs_eur']['selling_fees'] = '8'
        self.assertFalse(self.run_case([DE], destination_terms=terms)['DE']['review_candidate'])

    def test_unavailable_route_visible_not_flagged(self):
        r = self.run_case([DE], destination_terms={'DE':dict(access='unavailable',proof='fixture')})
        self.assertEqual(r['DE']['review_signal'], 'paid_spread')
        self.assertFalse(r['DE']['review_candidate'])
        self.assertIsNone(r['DE']['estimated_net_eur'])
        with self.assertRaises(ValueError):
            self.run_case([DE], destination_terms={'DE':dict(access='feasible')})

    def test_ask_context_not_payment(self):
        ask = dict(HR, status='active', paid_eur='', ask_eur='150')
        r = self.run_case([ask])['HR']
        self.assertEqual(r['review_signal'], 'ask_only_spread')
        self.assertIsNone(r['paid'])
        self.assertIsNone(r['estimated_net_eur'])
        r = self.run_case([ask, dict(HR, item_id='hr-paid')])['HR']
        self.assertFalse(r['review_candidate'])

    def test_partial_never_full_net_and_no_pool(self):
        second = dict(HR, sku='cpu', slot='cpu', confirmed=True)
        r = self.run_case([DE, second], units=[dict(DE, confirmed=True, slot='gpu'), second],
                          destination_terms={'DE':dict(access='feasible',proof='fixture',costs_eur=dict.fromkeys(COSTS,'0'))})
        self.assertEqual(r['DE']['paid']['unpriced_slots'], ['cpu'])
        self.assertIsNone(r['DE']['estimated_net_eur'])
        self.assertEqual(r['HR']['paid']['subtotal_eur'], 80)
        self.assertTrue(r['DE']['review_candidate'])

    def test_desktop_and_partout(self):
        desk = dict(DE, kind='desktop')
        r = self.run_case([desk, SI], units=[dict(desk, slot='desktop', confirmed=True)])
        self.assertTrue(r['DE']['review_candidate'])
        self.assertIsNone(r['SI']['paid'])
        pc = dict(listing='fixture', kind='desktop', complete_at_ask=True, ask_eur='95',
                  parts=[dict(DE, slot='gpu', confirmed=True)])
        r = part_screen(pc, [SI, DE], START, END)
        self.assertEqual(r['SI']['gross_gap_eur'], -5)
        self.assertIsNone(r['SI_with_EU_fallback'])
        self.assertTrue(r['destination_markets']['DE']['review_candidate'])

    def test_invalid_inputs(self):
        for patch in (dict(destination_terms={'GB':{}}),
                      dict(destination_terms={'DE':dict(costs_eur={'transport':'-1'})}),
                      dict(units=[dict(DE, confirmed=True, slot='gpu', basis='delivered')]),
                      dict(units=[])):
            with self.assertRaises(ValueError):
                self.run_case([DE], **patch)

    def test_supply_and_no_sales_are_neutral(self):
        asks = [dict(DE, item_id=f'ask-{i}', status='active', paid_eur='', ask_eur='150')
                for i in range(10)]
        cut = dict(asks[0], observed_utc='2026-12-03T00:00Z', ask_eur='140')
        r = self.run_case(asks + [cut, cut])['DE']
        activity = r['market_activity']['gpu']
        self.assertEqual(activity['active'], 10)
        self.assertEqual(activity['active_with_observed_cut'], 1)
        self.assertEqual(activity['verified_sales'], 0)
        self.assertTrue(activity['no_in_window_sale_observed'])
        self.assertEqual(activity['coverage'], 'not_established')
        self.assertTrue(r['review_candidate'])
        self.assertTrue(r['manual_review'])
        self.assertIsNone(r['estimated_net_eur'])
        unknown = self.run_case([])['SI']
        self.assertIsNone(unknown['market_activity']['gpu']['no_in_window_sale_observed'])
        self.assertTrue(unknown['manual_review'])
        sold = dict(asks[0], status='sold_unknown', observed_utc='2026-12-04T00:00Z')
        activity = self.run_case(asks + [sold])['DE']['market_activity']['gpu']
        self.assertEqual((activity['active'], activity['sold_unknown']), (9, 1))
        self.assertFalse(activity['no_in_window_sale_observed'])
