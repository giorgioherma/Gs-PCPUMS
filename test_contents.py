import unittest

from discovery import review
from test_scanners import MATCHED, CUT, event, selection, publish, screen, candidate
from exits import COSTS


def part(slot, sku, condition='used_working', **extra):
    return dict(MATCHED, slot=slot, sku=sku, kind='component', condition=condition,
                confirmed=True, inclusion='included', evidence='reviewed included at ask',
                condition_proof='reviewed condition', physical_ids=[slot]) | extra


def inventory(units, **extra):
    return dict(at_ask=True, inventory_complete=True, review_proof='fixture inventory',
                units=units) | extra


def sale(item, sku, price, condition='used_working', country='DE'):
    return event(item, country, 'verified_sale', price=str(price),
                 match=dict(MATCHED, sku=sku, condition=condition))


class BundleAndCondition(unittest.TestCase):
    def test_discovery_generic_and_multilingual_condition(self):
        r = review(dict(listing='fixture', observed_utc=CUT, title='Komplet',
                        description='Ryzen 7 5800X3D, RTX 3070, B550, 32 GB DDR4. GPU ne deluje.',
                        images=[dict(number=1, state='read', kind='box', region='seal',
                                     reading='factory sealed')]))
        self.assertTrue(r['multi_component_review'])
        self.assertIn('bundle', {x['type'] for x in r['offer_hints']})
        self.assertIn('faulty', {x['type'] for x in r['condition_hints']})
        self.assertIn('new_sealed', {x['type'] for x in r['condition_hints']})
        self.assertTrue({'cpu','gpu','motherboard','ram'} <= {x['type'] for x in r['component_hints']})
        self.assertNotIn('confirmed', r)

    def test_box_does_not_make_used_new(self):
        r = review(dict(listing='fixture', observed_utc=CUT, title='Used RTX 3070, original box',
                        description='working'))
        self.assertEqual({x['type'] for x in r['condition_hints']}, {'used_claimed','box_mentioned'})

    def test_bundle_positive_spread_and_condition_specific(self):
        sales = [sale('used-gpu','gpu',300), sale('sealed-gpu','gpu',550,'new_sealed'),
                 sale('faulty-gpu','gpu',20,'faulty'), sale('cpu','cpu',150)]
        v = publish(sales, [selection(r['item'],'sale_research') for r in sales])
        a = event('bundle', kind='bundle', price='300', match=None)
        contents = inventory([part('gpu','gpu','new_sealed'),part('cpu','cpu')],
                             destination_terms={'DE':dict(access='feasible',proof='fixture',costs_eur=dict.fromkeys(COSTS,'0'))})
        result = screen(v,[a],[candidate('bundle',routes=[],contents=contents)])
        r, = result['candidates']
        d = r['routes']['partout']['destinations']['DE']
        self.assertEqual(d['paid']['subtotal_eur'],700)
        self.assertEqual(d['estimated_net_eur'],400)
        self.assertEqual(r['acquisition_kind'],'bundle')
        self.assertEqual(result['interesting_listing_ids'],['bundle'])
        self.assertTrue(r['positive_spread_review'])
        self.assertEqual(r['routes']['partout']['resale_reporting']['unit_evidence'][0]['condition'],'new_sealed')
        contents['units'][0]['condition']='faulty'
        r, = screen(v,[a],[candidate('bundle',routes=[],contents=contents)])['candidates']
        self.assertEqual(r['routes']['partout']['destinations']['DE']['paid']['subtotal_eur'],170)
        self.assertFalse(r['positive_spread_review'])

    def test_desktop_subset_and_optional_not_counted(self):
        sales = [sale('gpu','gpu',400),sale('cpu','cpu',500)]
        v=publish(sales,[selection(r['item'],'sale_research') for r in sales])
        a=event('pc',kind='desktop',price='300',match=None)
        contents=inventory([part('gpu','gpu'),part('cpu','cpu',inclusion='optional'),
                            part('psu','unknown',confirmed=False,inclusion='unknown')],inventory_complete=False,
                           destination_terms={'DE':dict(access='feasible',proof='fixture',costs_eur=dict.fromkeys(COSTS,'0'))})
        r,=screen(v,[a],[candidate('pc',routes=[],contents=contents)])['candidates']
        d=r['routes']['partout']['destinations']['DE']
        self.assertEqual(d['paid']['subtotal_eur'],400)
        self.assertEqual(set(d['paid']['unpriced_slots']),{'psu','unlisted_contents'})
        self.assertIsNone(d['estimated_net_eur'])
        self.assertTrue(r['positive_spread_review'])
        self.assertTrue(r['manual_review'])

    def test_not_at_ask_and_overlapping_units(self):
        v=publish([],[])
        a=event('b',kind='bundle',match=None)
        c=candidate('b',routes=[],contents=inventory([part('gpu','gpu')],at_ask=False))
        r,=screen(v,[a],[c])['candidates']
        self.assertEqual(r['routes'],{})
        self.assertTrue(r['manual_review'])
        for units in ([part('kit','ram',physical_ids=['dimm1','dimm2']),part('dimm','ram',physical_ids=['dimm1'])],
                      [part('gpu','gpu',condition_proof='')],
                      [part('gpu','gpu',condition='unknown')]):
            with self.assertRaises(ValueError):
                screen(v,[a],[candidate('b',routes=[],contents=inventory(units))])

    def test_bundle_payment_never_component_reference(self):
        a=event('b',status='verified_sale',kind='bundle',price='500')
        v=publish([a],[selection('b','sale_research')])
        self.assertEqual(v['references'],[])
        self.assertEqual(v['gaps'][0]['reason'],'bundle total is not an individual component price')
        self.assertEqual(v['lifecycle_counts']['unique_items'],1)

    def test_reviewed_direct_condition_and_unknown(self):
        v=publish([],[])
        a=event('a',match=dict(MATCHED,condition='new_open',box='yes'))
        r,=screen(v,[a],[candidate('a',routes=[])])['candidates']
        self.assertEqual(r['reviewed_condition'],'new_open')
        self.assertEqual(r['reviewed_box'],'yes')
        r,=screen(v,[event('b',match=None)],[candidate('b',routes=[],snapshot=dict(observed_utc=CUT,title='sealed RTX 3070'))])['candidates']
        self.assertEqual(r['reviewed_condition'],'unknown')
        self.assertTrue(r['discovery']['condition_hints'])

    def test_unknown_condition_stays_reviewable(self):
        v = publish([], [])
        a = event('a', match=dict(MATCHED, condition='unknown'))
        r, = screen(v, [a], [candidate('a', routes=[])])['candidates']
        self.assertEqual(r['reviewed_condition'], 'unknown')
        self.assertTrue(r['manual_review'])

    def test_no_bundle_route_without_reviewed_contents(self):
        v = publish([], [])
        a = event('b', kind='bundle', match=None)
        route = dict(strategy='partout', review_proof='fixture', units=[part('gpu','gpu')])
        with self.assertRaises(ValueError):
            screen(v, [a], [candidate('b', routes=[route])])

    def test_no_working_price_fallback_for_faulty_or_open_box(self):
        s = sale('gpu', 'gpu', 300)
        v = publish([s], [selection('gpu', 'sale_research')])
        a = event('bundle', kind='bundle', price='100', match=None)
        for condition in ('faulty', 'new_open', 'new_sealed', 'refurbished'):
            r, = screen(v, [a], [candidate('bundle', routes=[], contents=inventory(
                [part('gpu','gpu',condition)]))])['candidates']
            d = r['routes']['partout']['destinations']['SI']
            self.assertIsNone(d['paid'])
            self.assertFalse(r['positive_spread_review'])
            self.assertTrue(r['manual_review'])

    def test_boxed_claims_and_faulty_language_examples(self):
        for title, expected in (
                ('New in box RTX 3070', {'new_claimed','box_mentioned'}),
                ('Teilepaket, GPU defekt, CPU ungetestet', {'faulty','untested'}),
                ('Scheda video sigillata', {'new_sealed'}),
                ('Grafična ne radi', {'faulty'}),
                ('GPU does not work', {'faulty'})):
            r = review(dict(listing='fixture', observed_utc=CUT, title=title))
            self.assertTrue(expected <= {x['type'] for x in r['condition_hints']})
            self.assertTrue(r['requires_review'])
        v = publish([], [])
        a = event('a', match=dict(MATCHED, condition='new_sealed'), match_proof='unknown')
        r, = screen(v, [a], [candidate('a', routes=[])])['candidates']
        self.assertEqual(r['reviewed_condition'], 'unknown')
