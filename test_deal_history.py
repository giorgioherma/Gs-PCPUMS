import copy
import unittest
from deal_history import update

MATCH = dict(sku='RTX 3090 Ti exact board', condition='used_working', warranty='none',
             months_left='unknown', transfer='unknown', box='no', receipt='no',
             accessories='standard', seller='private', basis='item')


def candidate(item, price, day, **extra):
    a = dict(source='fixture', listing_id=item, url='https://example.org/'+item,
             origin='SI', observed_utc=f'2026-12-{day:02d}T10:00Z', match=MATCH.copy(),
             match_proof='fixture', evidence='fixture')
    return dict(item=item, acquisition=a, acquisition_kind='component',
                active_as_observed=True, state='active', ask_eur=str(price),
                routes={}, positive_spread_review=False) | extra


def report(day, *candidates, rev='v1'):
    return dict(cutoff=f'2026-12-{day:02d}T12:00Z', valuation_cutoff='2026-12-01T10:00Z',
                archive_revision='fixture', valuation_revision=rev, candidates=list(candidates))


class History(unittest.TestCase):
    def test_baseline_and_lowest(self):
        a = update(report(2, candidate('a', 780, 2)))
        self.assertIsNone(a['comparisons']['a']['new_record_low'])
        b = update(report(3, candidate('b', 650, 3)), a['history'])
        r = b['comparisons']['b']
        self.assertEqual(r['comparable_items'], 1)
        self.assertTrue(r['new_record_low'])
        self.assertEqual(r['below_previous_low_pct'], '16.67')
        self.assertEqual(r['comparison_since_utc'], '2026-12-02T10:00Z')
        self.assertEqual(len(a['history']['records']), 1)

    def test_repeat_and_price_change(self):
        a = update(report(2, candidate('a', 780, 2)))['history']
        b = update(report(3, candidate('b', 650, 3)), a)['history']
        c = update(report(4, candidate('b', '650.00', 4)), b)
        self.assertFalse(c['comparisons']['b']['new_record_low'])
        self.assertEqual(len(c['history']['records']), 2)
        self.assertEqual(c['history']['records'][-1]['last_observed_utc'], '2026-12-04T10:00Z')
        d = update(report(5, candidate('b', 600, 5)), c['history'])
        self.assertTrue(d['comparisons']['b']['new_record_low'])
        self.assertEqual(d['comparisons']['b']['previous_own_ask_eur'], '650.00')
        self.assertEqual(d, update(report(5, candidate('b', 600, 5)), d['history']))

    def test_condition_country_and_basis(self):
        h = update(report(2, candidate('a', 780, 2)))['history']
        for field, value in [('condition','faulty'), ('basis','delivered'), ('sku','RTX 3090')]:
            c = candidate('b', 100, 3)
            c['acquisition']['match'][field] = value
            self.assertEqual(update(report(3,c),h)['comparisons']['b']['comparable_items'],0)
        c = candidate('b',100,3)
        c['acquisition']['origin']='HR'
        self.assertEqual(update(report(3,c),h)['comparisons']['b']['comparable_items'],0)

    def test_alias_and_stale(self):
        h=update(report(2,candidate('a',780,2)))['history']
        c=candidate('b',600,3)
        c['acquisition']['listing_id']='a'
        r=update(report(3,c),h)
        self.assertEqual(r['comparisons']['b']['comparable_items'],0)
        self.assertEqual(r['history']['records'][-1]['canonical_item'],'a')
        c=candidate('stale',100,2)
        self.assertEqual(update(report(4,c),r['history'])['comparisons']['stale']['comparable_items'],0)
        c['active_as_observed']=False
        self.assertEqual(update(report(4,c),r['history'])['comparisons']['stale']['status'],'no_reviewed_comparable_key')

    def test_paid_and_ask_context_separate(self):
        c=candidate('a',650,2)
        paid=dict(subtotal_eur='950',unpriced_slots=[],priced_slots={'gpu':dict(n=4,ids=['x','y','z','q'])})
        d=dict(paid=paid,ask_context=dict(paid,subtotal_eur='1100'),access='feasible',known_costs_eur='60',
               missing_costs=[],estimated_net_eur='240',estimated_roi_pct='33.80',review_signal='paid_spread')
        c['routes']={'component':dict(outlay_eur='650',destinations={'DE':d},resale_reporting={'eu_resale':{'DE':{'price_time_estimates':[dict(days=[2,7],scenario='quick') ]}}})}
        r=update(report(2,c))['history']['records'][0]['routes']['component']['destinations']['DE']
        self.assertEqual(r['paid']['outlay_below_reference_pct'],'31.58')
        self.assertEqual(r['asks']['outlay_below_reference_pct'],'40.91')
        self.assertEqual(r['price_time_estimates'][0]['days'],[2,7])
        paid['unpriced_slots']=['unknown']
        self.assertIsNone(update(report(2,c))['history']['records'][0]['routes']['component']['destinations']['DE']['paid']['outlay_below_reference_pct'])

    def test_revision_and_unpriced_kept(self):
        c=candidate('a',100,2)
        a=update(report(2,c))['history']
        b=update(report(3,c,rev='v2'),a)['history']
        self.assertEqual(len(b['records']),2)
        self.assertEqual(b['records'][0]['valuation_revision'],'v1')
        self.assertEqual(b['records'][1]['valuation_revision'],'v2')
        self.assertFalse(b['records'][1]['positive_spread_review'])
        with self.assertRaises(ValueError):
            update(report(1,c),b)

    def test_bundle_requires_complete_review(self):
        c=candidate('a',100,2,acquisition_kind='bundle')
        c['acquisition']['price_basis']='item'
        c['contents']=dict(at_ask=True,inventory_complete=True,units=[dict(MATCH,confirmed=True,inclusion='included')])
        h=update(report(2,c))['history']
        b=copy.deepcopy(c);b['item']='b';b['acquisition']['listing_id']='b';b['acquisition']['observed_utc']='2026-12-03T10:00Z';b['ask_eur']='80'
        self.assertTrue(update(report(3,b),h)['comparisons']['b']['new_record_low'])
        b['contents']['inventory_complete']=False
        self.assertEqual(update(report(3,b),h)['comparisons']['b']['status'],'no_reviewed_comparable_key')


if __name__ == '__main__':
    unittest.main()
