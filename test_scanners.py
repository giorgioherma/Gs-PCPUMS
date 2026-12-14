import copy
import unittest

from resale import MATCH
from scanners import digest, market, opportunity, verify
from test_croatia import DE

MATCHED = {k: DE[k] for k in MATCH}
CUT = '2026-12-14T16:00Z'


def event(item, country='SI', status='active', at='2026-12-01T10:00Z', price='100', **extra):
    row = dict(item=item, source=country+'-fixture', listing_id=item, url='https://example.org/'+item,
               origin=country, kind='component', observed_utc=at, status=status,
               evidence='fixture', match=MATCHED, match_proof='fixture')
    if status == 'active':
        row['ask_eur'] = price
    elif status == 'verified_sale':
        row.update(paid_eur=price, proof='fixture', sold=at[:10])
    return row | extra


def selection(item, purpose='market_sample', at='2026-12-01T10:00Z', **extra):
    return dict(item=item, purpose=purpose, selected_utc=at, selection_proof='fixture',
                admitted=True, admission_proof='fixture') | extra


def publish(events, selected):
    return market(dict(cutoff=CUT, start='2026-12-01', archive_revision='fixture',
                       coverage=[], observations=events, selections=selected))


def candidate(item, **extra):
    return dict(item=item, routes=[dict(strategy='component', review_proof='fixture',
                                       units=[dict(MATCHED, slot='gpu', kind='component', confirmed=True)])]) | extra


def screen(snapshot, events, candidates, **extra):
    return opportunity(dict(cutoff=CUT, archive_revision='fixture', valuation_revision=snapshot['revision'],
                            observations=events, candidates=candidates) | extra, snapshot)


class ScannerWorkflows(unittest.TestCase):
    def test_selected_sale_and_ordinary_supply_separate(self):
        a = event('ordinary')
        cut = event('ordinary', at='2026-12-02T10:00Z', price='90')
        sale = event('sold', 'DE', 'verified_sale', price='150')
        v = publish([a, cut, sale, event('deal', price='1')],
                    [selection('ordinary'), selection('sold', 'sale_research')])
        r, = v['references']
        self.assertEqual(r['by_country']['SI']['ask']['median_eur'], '90')
        self.assertEqual(r['by_country']['DE']['paid']['median_eur'], '150')
        self.assertEqual(r['market_activity']['SI']['active_with_observed_cut'], 1)
        self.assertNotIn('DE', r['market_activity'])
        self.assertEqual(len(v['valuation_rows']), 3)
        self.assertEqual(v['lifecycle_counts']['unique_items'], 3)
        verify(v)
        self.assertEqual(v, publish([sale, cut, a, event('deal', price='1'), a],
                                    [selection('sold', 'sale_research'), selection('ordinary')]))

    def test_outcome_and_conflicts(self):
        a = event('a')
        sold = event('a', status='sold_unknown', at='2026-12-02T10:00Z')
        r, = publish([a, sold], [selection('a')])['references']
        self.assertEqual(r['market_activity']['SI']['sold_unknown'], 1)
        self.assertEqual(r['evidence_score'], 0)
        with self.assertRaises(ValueError):
            publish([a, sold], [selection('a', at='2026-12-02T10:00Z')])
        paid = event('a', status='verified_sale', at='2026-12-03T10:00Z')
        conflict = event('a', status='verified_sale', at='2026-12-04T10:00Z', price='200')
        v = publish([a, paid, conflict], [selection('a')])
        self.assertEqual(v['references'], [])
        self.assertEqual(v['gaps'][0]['reason'], 'unknown origin or conflicting lifecycle')

    def test_failed_refresh_and_pending(self):
        a = event('a')
        failure = event('a', status='fetch_failed', at='2026-12-02T10:00Z')
        v = publish([a, failure], [selection('a')])
        self.assertEqual(v['references'][0]['evidence_score'], 0)
        self.assertTrue(v['followups'])
        self.assertEqual(publish([a], [selection('a', admitted=False)])['references'], [])

    def test_revision_and_self_comparison(self):
        a = event('a', price='100')
        v = publish([a], [selection('a')])
        alias = dict(a, item='renamed', ask_eur='40')
        r, = screen(v, [alias], [candidate('renamed')])['candidates']
        self.assertEqual(r['excluded_reference_items'], ['a', 'renamed'])
        self.assertFalse(r['positive_spread_review'])
        self.assertTrue(r['manual_review'])
        corrupt = copy.deepcopy(v)
        corrupt['references'][0]['evidence_score'] = 4
        with self.assertRaises(ValueError):
            verify(corrupt)
        corrupt['revision'] = digest({k:x for k,x in corrupt.items() if k != 'revision'})
        with self.assertRaises(ValueError):
            verify(corrupt)
        with self.assertRaises(ValueError):
            screen(v, [a], [candidate('a')], valuation_revision='wrong')

    def test_foreign_positive_local_negative_and_unknown_costs(self):
        si = event('si', status='verified_sale', price='50')
        de = event('de', 'DE', 'verified_sale', price='150')
        v = publish([si, de], [selection('si', 'sale_research'), selection('de', 'sale_research')])
        r, = screen(v, [event('lead', price='100')], [candidate('lead')])['candidates']
        exits = r['routes']['component']['destinations']
        self.assertFalse(exits['SI']['review_candidate'])
        self.assertTrue(exits['DE']['review_candidate'])
        self.assertIsNone(exits['DE']['estimated_net_eur'])
        self.assertTrue(r['positive_spread_review'])

    def test_unknown_and_inactive_still_reviewable(self):
        v = publish([], [])
        a = event('lead')
        r, = screen(v, [a], [candidate('lead')])['candidates']
        self.assertTrue(r['active_as_observed'])
        self.assertFalse(r['positive_spread_review'])
        self.assertTrue(r['manual_review'])
        r, = screen(v, [a, event('lead', status='fetch_failed', at='2026-12-02T10:00Z')],
                    [candidate('lead')])['candidates']
        self.assertFalse(r['active_as_observed'])
        self.assertEqual(r['routes'], {})
        self.assertTrue(r['manual_review'])

    def test_reviewed_desktop_routes(self):
        v = publish([], [])
        a = event('pc', kind='desktop')
        unit = dict(MATCHED, slot='desktop', kind='desktop', confirmed=True)
        routes = [dict(strategy='complete_pc', review_proof='fixture', units=[unit]),
                  dict(strategy='partout', review_proof='fixture', units=[dict(unit, kind='component')])]
        r, = screen(v, [a], [candidate('pc', routes=routes)])['candidates']
        self.assertEqual(set(r['routes']), {'complete_pc', 'partout'})
        self.assertEqual(r['routes']['partout']['outlay_eur'], '100')
        assembly = dict(strategy='assembly', outlay_eur='99', review_proof='fixture', units=[unit])
        with self.assertRaises(ValueError):
            screen(v, [a], [candidate('pc', routes=[assembly])])

    def test_future_and_unresolved_hints(self):
        v = publish([], [])
        with self.assertRaises(ValueError):
            screen(v, [], [], cutoff='2026-12-13T16:00Z')
        a = event('pc', kind='desktop')
        r, = screen(v, [a], [candidate('pc', routes=[], snapshot=dict(observed_utc=a['observed_utc'],
                        title='Gaming PC', description='RTX 3090 Ti'))])['candidates']
        self.assertTrue(r['discovery']['hints'])
        self.assertTrue(r['manual_review'])
        self.assertEqual(r['routes'], {})

    def test_known_cost_roi_and_cohort_guard(self):
        from exits import COSTS
        v = publish([event('sale', 'DE', 'verified_sale', price='150')],
                    [selection('sale', 'sale_research')])
        c = candidate('lead')
        route = c['routes'][0]
        route['destination_terms'] = {'DE': dict(access='feasible', proof='fixture',
                                                   costs_eur=dict.fromkeys(COSTS, '0'))}
        r, = screen(v, [event('lead')], [c])['candidates']
        self.assertEqual(r['routes']['component']['destinations']['DE']['estimated_roi_pct'], '50.00')
        self.assertTrue(r['availability_recheck_required'])
        route['units'][0]['sku'] = 'different'
        with self.assertRaises(ValueError):
            screen(v, [event('lead')], [c])

    def test_crosspost_conflicting_asks(self):
        a = event('a')
        alias = dict(a, source='second', listing_id='alias', link_proof='fixture', ask_eur='120')
        v = publish([a, alias], [selection('a')])
        self.assertEqual(v['references'][0]['evidence_score'], 0)
        r, = screen(v, [a, alias], [candidate('a')])['candidates']
        self.assertFalse(r['active_as_observed'])
        self.assertTrue(r['manual_review'])

    def test_risk_summary_in_both_workflows_no_automatic_penalty(self):
        warnings = dict(flags={'extreme_price': 'observed price',
                               'photo_mismatch': 'reviewed photo'},
                        routes={'shipping': {'flags': {'external_payment_link': 'terms'}}})
        v = publish([event('sale', 'DE', 'verified_sale', price='150'),
                     event('pending')],
                    [selection('sale', 'sale_research', risk=warnings),
                     selection('pending', admitted=False)])
        summary = v['risk_summary']
        self.assertEqual(summary['assessed_items'], 2)
        self.assertEqual(summary['flagged_items'], ['sale'])
        self.assertEqual(summary['flagged_valuation_items'], ['sale'])
        self.assertEqual(summary['incomplete_listing_checks'], ['pending', 'sale'])
        self.assertEqual(summary['payment_warnings'], [{'item': 'sale', 'routes': ['shipping']}])
        self.assertEqual(v['references'][0]['by_country']['DE']['paid']['median_eur'], '150')
        verify(v)
        result = screen(v, [event('lead')], [candidate('lead', risk=warnings)])
        self.assertEqual(result['risk_summary']['flagged_items'], ['lead'])
        self.assertEqual(result['risk_summary']['payment_warnings'],
                         [{'item': 'lead', 'routes': ['shipping']}])
        r, = result['candidates']
        self.assertTrue(r['positive_spread_review'])
        self.assertTrue(r['manual_review'])
        self.assertFalse(result['notification_dispatched'])

    def test_missing_risk_evidence_is_not_clearance(self):
        v = publish([event('a')], [selection('a')])
        self.assertEqual(v['risk_summary']['flagged_items'], [])
        self.assertEqual(v['risk_summary']['incomplete_listing_checks'], ['a'])
        r = screen(v, [event('b')], [candidate('b')])
        self.assertEqual(r['risk_summary']['incomplete_listing_checks'], ['b'])
        self.assertEqual(r['candidates'][0]['risk']['listing_risk']['assessment'],
                         'insufficient coverage')
