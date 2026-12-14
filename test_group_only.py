"""Group-only evidence must never create an invented exact SKU or a paid ask."""
import copy
import json
import unittest

from scanners import digest, verify
from test_scanners import event, selection, publish, screen
from test_supporting_values import sample, spec, unit
from deal_history import update


def group_event(item, s, price='100', status='active', **extra):
    e = event(item, status=status, price=price, match=None,
              supporting_group=dict(specification=s, condition='used_working',
                                    basis='item', proof='synthetic reviewed standalone unit'))
    return e | extra


class GroupOnly(unittest.TestCase):
    def test_group_only_asks_and_paid_separate_and_no_exact_sku(self):
        d4 = spec('ram', generation='DDR4', capacity_gb=32)
        d5 = dict(d4, generation='DDR5')
        a = group_event('a', d4, '100')
        b = group_event('b', d4, '120', status='verified_sale')
        c = group_event('c', d5, '200')
        v = publish([a,b,c], [selection('a'),selection('b','sale_research'),selection('c')])
        self.assertEqual(v['references'],[])
        self.assertEqual(v['valuation_rows'],[])
        self.assertEqual(len(v['supporting_group_rows']),3)
        self.assertTrue(all(r['sku'] is None for r in v['supporting_group_rows']))
        self.assertEqual({(g['specification']['generation'],g['price_type'],g['median_eur']) for g in v['supporting_references']['groups']},
                         {('DDR4','ask','100'),('DDR4','paid','120'),('DDR5','ask','200')})
        verify(json.loads(json.dumps(v)))

    def test_failed_refresh_terminal_bundle_and_pending_not_admitted(self):
        p = spec('psu',wattage=750)
        a=group_event('a',p)
        for events, selected in (
            ([a,event('a',status='fetch_failed',at='2026-12-02T10:00Z')],[selection('a')]),
            ([a,dict(a,status='sold_unknown',ask_eur=None,observed_utc='2026-12-02T10:00Z')],[selection('a')]),
            ([group_event('a',p,kind='bundle')],[selection('a')]),
            ([a],[selection('a',admitted=False)]),
            ([a],[selection('a','sale_research')]),
            ([group_event('a',spec('ram',capacity_gb=32))],[selection('a')]),
            ([group_event('a',p,observed_utc='2026-11-30T10:00Z')],[selection('a')])):
            with self.subTest(events=events, selected=selected):
                v=publish(events,selected)
                self.assertFalse(v.get('supporting_group_rows'))
                self.assertEqual(v['references'],[])

    def test_tampering_and_missing_admission_rejected(self):
        v=publish([group_event('a',spec('psu',wattage=750))],[selection('a')])
        for change in ('price','admission','alias'):
            damaged=copy.deepcopy(v)
            if change=='price':
                damaged['supporting_references']['groups'][0]['median_eur']='9999'
            elif change=='admission':
                damaged['selections'][0].pop('group_only')
            else:
                damaged['supporting_group_rows'][0]['listing_id']='another'
            damaged['revision']=digest({k:x for k,x in damaged.items() if k!='revision'})
            with self.assertRaises(ValueError):
                verify(damaged)

    def test_replay_latest_and_self_excluded_context_history(self):
        p=spec('psu',wattage=750)
        a=group_event('a',p,'40')
        cut=dict(a,ask_eur='30',observed_utc='2026-12-02T10:00Z')
        b=group_event('b',p,'60')
        v=publish([a,cut,b,cut],[selection('a'),selection('b')])
        self.assertEqual(v['supporting_references']['groups'][0]['median_eur'],'45')
        candidate=dict(item='renamed',routes=[dict(strategy='component',review_proof='synthetic',
                                                units=[unit('psu',p)])])
        acquisition=dict(a,item='renamed',ask_eur='10')
        report=screen(v,[acquisition],[candidate])
        r=report['candidates'][0]
        self.assertEqual(r['excluded_reference_items'],['a','renamed'])
        self.assertFalse(r['positive_spread_review'])
        route=r['routes']['component']
        self.assertIsNone(route['destinations']['SI']['estimated_net_eur'])
        self.assertEqual(route['supporting_context'][0]['references'][0]['median_eur'],'60')
        self.assertEqual(route['supporting_context'][0]['references'][0]['n'],1)
        h=update(json.loads(json.dumps(report,default=str)))['history']
        self.assertEqual(h['records'][0]['routes']['component']['supporting_context'],route['supporting_context'])

    def test_exact_and_group_only_population_once(self):
        from scanners import market
        from test_scanners import CUT
        p=spec('psu',wattage=750)
        e,s,a=sample('exact',p,'50',status='active')
        b=group_event('partial',p,'30')
        doc=dict(cutoff=CUT,start='2026-12-01',archive_revision='fixture',coverage=[],
                 observations=[e,b],selections=[s,selection('partial')],supporting_annotations=[a])
        v=market(doc)
        self.assertEqual(len(v['references']),1)
        self.assertEqual(len(v['supporting_group_rows']),1)
        g=v['supporting_references']['groups'][0]
        self.assertEqual((g['n'],g['median_eur']),(2,'40'))
        self.assertEqual({e['sku'] for e in g['evidence']},{None,'fixture-exact'})
        doc['supporting_annotations'].append(dict(a,item='partial'))
        with self.assertRaises(ValueError):
            market(doc)
