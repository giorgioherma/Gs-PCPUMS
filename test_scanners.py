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

    def test_resale_report_separate_si_hr_and_eu(self):
        rows = [event('si1', status='verified_sale', price='100'),
                event('si2', status='verified_sale', price='140'),
                event('hr', 'HR', 'verified_sale', price='120'),
                event('de', 'DE', 'verified_sale', price='180')]
        v = publish(rows, [selection(r['item'], 'sale_research') for r in rows])
        r, = v['resale_reporting']
        self.assertEqual(r['slovenian_market']['SI']['paid']['middle_half_eur'], ['110.00','130.00'])
        self.assertEqual(r['slovenian_market']['HR_comparator']['paid']['n'], 1)
        self.assertIsNone(r['slovenian_market']['HR_comparator']['paid']['middle_half_eur'])
        self.assertFalse(r['slovenian_market']['pooled'])
        self.assertEqual(set(r['eu_resale']), {'DE', 'HR'})
        self.assertEqual(r['eu_resale']['DE']['timing_status'], 'unknown')
        verify(v)

    def test_resale_estimate_pair_and_conditional_net(self):
        from exits import COSTS
        sale = event('de', 'DE', 'verified_sale', price='180')
        e = dict(MATCHED, kind='component', country='DE', scenario='quick',
                 price_low_eur='150', price_high_eur='170', days=[2, 5],
                 evidence_ids=['de'], rationale='fixture price judgment', timing_basis='fixture follow-up')
        v = market(dict(cutoff=CUT, start='2026-12-01', archive_revision='fixture',
                        coverage=[], observations=[sale], selections=[selection('de', 'sale_research')],
                        resale_estimates=[e]))
        c = candidate('lead')
        c['routes'][0]['destination_terms'] = {'DE':dict(access='feasible', proof='fixture',
                                                        costs_eur=dict.fromkeys(COSTS,'0'))}
        r, = screen(v, [event('lead')], [c])['candidates']
        report = r['routes']['component']['resale_reporting']
        pair, = report['eu_resale']['DE']['price_time_estimates']
        self.assertEqual(pair['days'], [2,5])
        self.assertEqual(pair['conditional_net_range_eur'], ['50','70'])
        self.assertIsNone(report['portfolio_selling_time_days'])
        self.assertEqual(report['unit_evidence'][0]['eu_resale']['DE']['timing_status'], 'reviewed_estimate')
        c['routes'][0].pop('destination_terms')
        r, = screen(v, [event('lead')], [c])['candidates']
        self.assertIsNone(r['routes']['component']['resale_reporting']['eu_resale']['DE']['price_time_estimates'][0]['conditional_net_range_eur'])
        for patch in (dict(country='SI'), dict(evidence_ids=['other']), dict(days=[5,2]), dict(timing_basis='')):
            with self.assertRaises(ValueError):
                market(dict(cutoff=CUT, start='2026-12-01', archive_revision='fixture',
                            coverage=[], observations=[sale], selections=[selection('de', 'sale_research')],
                            resale_estimates=[dict(e, **patch)]))

    def test_resale_estimates_exclude_candidate_and_keep_old_snapshot(self):
        a = event('a')
        e = dict(MATCHED, kind='component', country='SI', scenario='typical',
                 price_low_eur='90', price_high_eur='110', days=None,
                 evidence_ids=['a'], rationale='fixture asking context')
        v = market(dict(cutoff=CUT, start='2026-12-01', archive_revision='fixture',
                        coverage=[], observations=[a], selections=[selection('a')], resale_estimates=[e]))
        r, = screen(v, [dict(a, ask_eur='40')], [candidate('a')])['candidates']
        self.assertEqual(r['routes']['component']['resale_reporting']['unit_evidence'][0]['slovenian_market']['SI']['price_time_estimates'], [])
        old = {k:x for k,x in v.items() if k not in {'resale_reporting','resale_estimates','resale_reporting_version','revision'}}
        old['revision'] = digest(old)
        verify(old)
        corrupt = copy.deepcopy(v)
        corrupt['resale_reporting'][0]['slovenian_market']['SI']['asks']['n'] = 999
        corrupt['revision'] = digest({k:x for k,x in corrupt.items() if k != 'revision'})
        with self.assertRaises(ValueError):
            verify(corrupt)


    def test_sale_tracking_separates_purpose_and_price_admission(self):
        a = event('ordinary')
        sold = event('ordinary', status='sold_unknown', at='2026-12-02T10:00Z')
        failed = event('ordinary', status='fetch_failed', at='2026-12-03T10:00Z')
        target = event('target', 'HR', 'sold_unknown')
        paid = event('paid', 'HR', 'verified_sale', price='150')
        undated = event('undated', 'HR', 'verified_sale', price='160', sold='')
        unknown = event('expired-item', status='expired')
        v = publish([a, sold, sold, failed, target, paid, undated, unknown],
                    [selection('ordinary', admitted=False),
                     selection('target', 'sale_research'),
                     selection('paid', 'sale_research'),
                     selection('undated', 'sale_research')])
        report = v['sale_tracking']
        groups = {(g['purpose'], g['origin']): g for g in report['groups']}
        ordinary = groups['market_sample', 'SI']
        self.assertEqual(ordinary['tracked'], 1)
        self.assertEqual(ordinary['states'], {'sold_unknown': 1})
        self.assertEqual(ordinary['marker_seen'], 1)
        self.assertEqual(ordinary['failed_refresh'], 1)
        self.assertEqual(ordinary['verified_payment'], 0)
        targeted = groups['sale_research', 'HR']
        self.assertEqual(targeted['tracked'], 3)
        self.assertEqual(targeted['marker_seen'], 1)
        self.assertEqual(targeted['verified_payment'], 2)
        self.assertEqual(targeted['verified_payment_dated'], 1)
        self.assertEqual(groups['unselected', 'SI']['states'], {'expired': 1})
        records = {r['item']: r for r in report['items']}
        self.assertIsNone(records['target']['paid_eur'])
        self.assertIsNone(records['target']['sale_date'])
        self.assertEqual(records['ordinary']['first_marker_observed_utc'], sold['observed_utc'])
        self.assertEqual(records['paid']['paid_eur'], '150')
        self.assertEqual(v['references'][0]['by_country']['HR']['paid']['n'], 1)
        verify(v)

    def test_sale_tracking_reactivation_alias_and_cutoff(self):
        a = event('a')
        sold = event('a', status='sold_unknown', at='2026-12-02T10:00Z')
        active = event('a', at='2026-12-03T10:00Z')
        alias = dict(active, source='second', listing_id='alias', link_proof='fixture')
        future = event('a', status='verified_sale', at='2026-12-15T10:00Z')
        v = publish([a, sold, active, alias, future], [selection('a')])
        r, = v['sale_tracking']['items']
        self.assertEqual(r['observed_status'], 'active')
        self.assertEqual(r['first_marker_observed_utc'], sold['observed_utc'])
        self.assertIsNone(r['paid_eur'])
        g, = v['sale_tracking']['groups']
        self.assertEqual(g['tracked'], 1)
        self.assertEqual(g['states'], {'active': 1})
        self.assertEqual(g['marker_seen'], 1)
        self.assertEqual(g['verified_payment'], 0)
        self.assertEqual(v, publish([alias, active, sold, a, a, future], [selection('a')]))
