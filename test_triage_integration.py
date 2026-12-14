"""Exercise the actual Scanner A -> triage -> Scanner B -> history handoff."""
import copy
import json
import unittest

from deal_history import update
from scanners import digest
from test_scanners import CUT, MATCHED, event, selection, publish, screen, candidate
from triage import triage


def lead(item='lead', price='120', **extra):
    return dict(listing=item, source='SI-fixture', listing_id=item,
                url='https://example.org/'+item, observed_utc='2026-12-14T10:00Z',
                status='active', status_proof='fixture reviewed', offer_type='hardware',
                kind='component', origin='SI', match=MATCHED.copy(), match_proof='fixture',
                ask_eur=price) | extra


def document(v, *rows):
    return dict(cutoff=CUT, valuation_revision=v['revision'], max_valuation_age_seconds=0,
                observations=list(rows))


def review(*countries):
    return dict(all_plausible_strategies_reviewed=True, all_plausible_destinations_reviewed=True,
                unknown_value_units=False, proof='fixture complete route review',
                scenarios=[dict(strategy='component', country=c, proof='fixture',
                                units=[dict(MATCHED, kind='component', slot='gpu', confirmed=True)])
                           for c in countries])


class TriageIntegration(unittest.TestCase):
    def test_real_snapshot_foreign_route_and_serialized_history(self):
        v = publish([event('local', status='verified_sale', price='100'),
                     event('foreign', 'DE', 'verified_sale', price='180')],
                    [selection('local','sale_research'), selection('foreign','sale_research')])
        v = json.loads(json.dumps(v))
        r = triage(document(v, lead(economic_review=review('SI','DE'))), v)
        self.assertEqual(r['detail_queue'], ['lead'])
        self.assertEqual(r['decisions'][0]['reason'], 'potential_gross_value')
        self.assertEqual(r['decisions'][0]['markers'][1]['highest_supported_receipts_eur'], '180')
        report = screen(v, [event('lead', price='120')], [candidate('lead')])
        self.assertTrue(report['candidates'][0]['positive_spread_review'])
        h = update(json.loads(json.dumps(report, default=str)))['history']
        self.assertEqual(h['records'][0]['routes']['component']['destinations']['DE']['paid']['outlay_below_reference_pct'], '33.33')

    def test_real_snapshot_nonpositive_and_tampered(self):
        v = publish([event('local', status='verified_sale', price='100')],
                    [selection('local','sale_research')])
        r = triage(document(v, lead(economic_review=review('SI'))), v)
        self.assertEqual(r['counts']['deprioritize'], 1)
        broken = copy.deepcopy(v)
        broken['references'][0]['by_country']['SI']['paid']['max_eur'] = '9999'
        broken['revision'] = digest({k:x for k,x in broken.items() if k != 'revision'})
        with self.assertRaises(ValueError):
            triage(document(broken, lead()), broken)

    def test_real_alias_self_comparison(self):
        v = publish([event('lead', price='150')], [selection('lead')])
        row = lead('renamed', price='100', listing_id='lead', economic_review=review('SI'))
        r = triage(document(v,row), v)
        self.assertEqual(r['detail_queue'], ['renamed'])
        self.assertTrue(r['decisions'][0]['markers'][0]['priced_units'][0]['self_reference_withheld'])
        self.assertIsNone(r['decisions'][0]['markers'][0]['highest_supported_receipts_eur'])
