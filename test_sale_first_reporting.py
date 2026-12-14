"""Sale-first market presentation; all values are synthetic fixtures."""
import copy
import unittest

from resale_report import market_views
from scanners import digest, verify
from test_scanners import event, selection, publish, screen, candidate
from test_sold_prices import timed, marker


def rehash(v):
    v['revision'] = digest({k: x for k, x in v.items() if k != 'revision'})
    return v


class SaleFirstReporting(unittest.TestCase):
    def test_paid_proxy_and_active_separate_by_country(self):
        rows = [timed(event('a', price='400')), marker('a', price='330'),
                event('paid', status='verified_sale', price='280'),
                event('asking', price='500'), marker('hr', 'HR', price='300'),
                marker('de', 'DE', price='250')]
        v = publish(rows, [selection(i, 'market_sample' if i == 'asking' else 'sale_research') for i in
                           ('a', 'paid', 'asking', 'hr', 'de')])
        report, = v['resale_reporting']
        si = report['slovenian_market']['SI']
        self.assertEqual(si['paid']['median_eur'], '280')
        self.assertEqual(si['sold_associated_asks']['pre_marker_ask']['median_eur'], '400')
        self.assertEqual(si['sold_associated_asks']['marker_displayed_ask']['median_eur'], '330')
        self.assertEqual(si['unique_sold_proxy_items'], 1)
        self.assertEqual(si['asks']['median_eur'], '500')
        self.assertEqual(si['sold_associated_asks']['pre_marker_ask']['evidence_ids'], ['a'])
        self.assertEqual(si['sold_associated_asks']['pre_marker_ask']['price_type'], 'historical_ask_not_payment')
        self.assertTrue(si['sold_associated_asks']['pre_marker_ask']['first_marker_observed_utc'])
        self.assertEqual(report['slovenian_market']['HR_comparator']['paid']['n'], 0)
        self.assertEqual(report['slovenian_market']['HR_comparator']['sold_associated_asks']['marker_displayed_ask']['median_eur'], '300')
        self.assertEqual(report['eu_resale']['DE']['sold_associated_asks']['marker_displayed_ask']['median_eur'], '250')
        verify(v)

    def test_proxy_only_cohorts_not_economic_references(self):
        m = marker('a', 'DE', price='100')
        f = marker('b', 'SI', price='40', match=dict(m['match'], condition='faulty'))
        v = publish([m, f], [selection('a', 'sale_research'), selection('b', 'sale_research')])
        self.assertEqual(v['references'], [])
        self.assertEqual(len(v['resale_reporting']), 2)
        working = next(r for r in v['resale_reporting'] if r['condition'] == m['match']['condition'])
        self.assertEqual(working['eu_resale']['DE']['sold_associated_asks']['marker_displayed_ask']['n'], 1)
        self.assertEqual(working['eu_resale']['DE']['paid']['n'], 0)
        lead = event('lead', price='10')
        baseline = publish([], [])
        actual, = screen(v, [lead], [candidate('lead')])['candidates']
        prior, = screen(baseline, [lead], [candidate('lead')])['candidates']
        self.assertEqual(actual['routes']['component']['destinations']['SI'],
                         prior['routes']['component']['destinations']['SI'])
        de = actual['routes']['component']['destinations']['DE']
        self.assertIsNone(de['paid'])
        self.assertIsNone(de['estimated_net_eur'])
        self.assertTrue(actual['approximate_spread_review'])
        self.assertFalse(actual['positive_spread_review'])

    def test_legacy_and_tampered_projection(self):
        v = publish([marker('a', price='100')], [selection('a', 'sale_research')])
        self.assertEqual(v['resale_reporting_version'], 2)
        legacy = copy.deepcopy(v)
        legacy.pop('resale_reporting_version')
        legacy['resale_reporting'] = market_views(legacy['references'], legacy['resale_estimates'])
        verify(rehash(legacy))
        corrupt = copy.deepcopy(v)
        corrupt['resale_reporting'][0]['slovenian_market']['SI']['sold_associated_asks']['marker_displayed_ask']['median_eur'] = '999'
        with self.assertRaises(ValueError):
            verify(rehash(corrupt))
        self.assertEqual(publish([], [])['resale_reporting'], [])

    def test_proxy_cannot_admit_forecast(self):
        from scanners import market
        m = marker('a', price='100')
        estimate = dict(m['match'], kind='component', country='SI', scenario='typical',
                        price_low_eur='100', price_high_eur='100', evidence_ids=['a'],
                        rationale='fixture')
        with self.assertRaises(ValueError):
            market(dict(cutoff='2026-12-14T16:00Z', start='2026-12-01',
                        archive_revision='fixture', coverage=[], observations=[m],
                        selections=[selection('a', 'sale_research')], resale_estimates=[estimate]))
