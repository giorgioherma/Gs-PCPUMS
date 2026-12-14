import copy
import json
import unittest

from scanners import market, verify, digest
from supporting_values import unit_context
from test_scanners import event, selection, screen, MATCHED, CUT
from deal_history import update


def spec(category, **kw):
    return dict(category=category, **kw)


def sample(item, s, price, country='SI', status='verified_sale', condition='used_working'):
    m = dict(MATCHED, sku='fixture-'+item, condition=condition, basis='item')
    e = event(item,country,status,price=price,match=m)
    a = dict(item=item,sku=m['sku'],observed_utc=e['observed_utc'],specification=s,proof='fixture reviewed specs')
    return e, selection(item,'sale_research' if status=='verified_sale' else 'market_sample'), a


def publish(*samples):
    return market(dict(cutoff=CUT,start='2026-12-01',archive_revision='fixture',coverage=[],
                       observations=[s[0] for s in samples],selections=[s[1] for s in samples],
                       supporting_annotations=[s[2] for s in samples]))


def unit(slot, s, **extra):
    return dict(slot=slot,kind='component',confirmed=False,inclusion='included',
                condition='used_working',supporting_spec=dict(s,proof='fixture')) | extra


def context(v,u):
    return unit_context([u],v['supporting_references'])[0]


class SupportingValues(unittest.TestCase):
    def test_psu_wattage_median_country_condition_and_asks(self):
        p=spec('psu',wattage=750)
        v=publish(sample('a',p,'20'),sample('b',p,'30'),sample('c',p,'200'),
                  sample('d',spec('psu',wattage=850),'80'),
                  sample('e',p,'100','DE'),sample('f',p,'300',status='active'),
                  sample('g',p,'90',condition='new_sealed'))
        refs=context(v,unit('psu',p))['references']
        si=next(g for g in refs if g['country']=='SI' and g['price_type']=='paid')
        self.assertEqual((si['median_eur'],si['n']),('30',3))
        self.assertEqual(len(refs),3)
        self.assertEqual({e['item'] for e in si['evidence']},{'a','b','c'})
        verify(json.loads(json.dumps(v)))

    def test_ram_brand_generation_and_quantity(self):
        d4=spec('ram',generation='DDR4',capacity_gb=32)
        d5=dict(d4,generation='DDR5')
        v=publish(sample('a',dict(d4,brand='Corsair',module_count=2),'35'),
                  sample('b',dict(d4,brand='Other',module_count=2),'25'),
                  sample('c',dict(d5,brand='Corsair',module_count=2),'120'))
        brand=context(v,unit('ram',dict(d4,brand='corsair',module_count=2)))
        self.assertEqual(brand['references'][0]['median_eur'],'35')
        self.assertFalse(brand['possible_lower_value'])
        unknown=context(v,unit('ram',d4))
        self.assertTrue(unknown['possible_lower_value'])
        self.assertEqual(unknown['references'][0]['median_eur'],'30')
        self.assertEqual(context(v,unit('ram',d5))['references'][0]['median_eur'],'120')
        self.assertEqual(context(v,unit('ram',spec('ram',capacity_gb=32)))['references'],[])
        self.assertEqual(context(v,unit('ram',dict(d4,brand='unseen')))['references'],[])

    def test_case_cooler_context_missing_details_no_assumed_condition(self):
        v=publish(sample('a',spec('case',type='tower'),'25'),
                  sample('b',spec('case',type='small'),'45'),
                  sample('c',spec('cooler',type='air'),'15'),
                  sample('d',spec('cooler',type='aio'),'55',condition='new_sealed'))
        r=context(v,unit('case',spec('case'),inclusion='unknown',condition='unknown'))
        self.assertTrue(r['conditional'])
        self.assertFalse(r['presence_reviewed'])
        self.assertFalse(r['confirmed_proceeds'])
        self.assertEqual(r['references'][0]['median_eur'],'35')
        r=context(v,unit('cooler',spec('cooler'),condition='unknown'))
        self.assertEqual({g['condition'] for g in r['references']},{'used_working','new_sealed'})
        self.assertEqual(unit_context([unit('x',spec('case'),inclusion='optional')],v['supporting_references']),[])

    def test_recompute_tamper_and_revision_change(self):
        p=spec('psu',wattage=750)
        v=publish(sample('a',p,'30'))
        newer=publish(sample('a',p,'60'))
        self.assertNotEqual(v['revision'],newer['revision'])
        self.assertEqual(context(newer,unit('psu',p))['references'][0]['median_eur'],'60')
        v['supporting_references']['groups'][0]['median_eur']='9999'
        v['revision']=digest({k:x for k,x in v.items() if k!='revision'})
        with self.assertRaisesRegex(ValueError,'Supporting references'):
            verify(v)

    def test_ineligible_annotations_and_binding(self):
        p=spec('psu',wattage=750)
        e,s,a=sample('a',p,'50',status='active')
        v=publish((e,dict(s,admitted=False),a))
        self.assertEqual(v['supporting_references']['groups'],[])
        with self.assertRaises(ValueError):
            publish((e,s,dict(a,sku='another')))
        with self.assertRaises(ValueError):
            publish((e,s,dict(a,observed_utc='2026-12-02T10:00Z')))

    def test_actual_scanner_and_history_preserve_separate_context(self):
        p=spec('psu',wattage=750)
        v=publish(sample('a',p,'30'),sample('b',p,'50'))
        e=event('a',price='10',match=dict(MATCHED,sku='fixture-a',basis='item'))
        candidate=dict(item='a',routes=[dict(strategy='component',review_proof='fixture',
                                              units=[unit('psu',p)])])
        report=screen(v,[e],[candidate])
        route=report['candidates'][0]['routes']['component']
        self.assertIsNone(route['destinations']['SI']['estimated_net_eur'])
        self.assertFalse(report['candidates'][0]['positive_spread_review'])
        r=route['supporting_context'][0]['references'][0]
        self.assertEqual((r['median_eur'],r['n']),('50',1))
        h=update(json.loads(json.dumps(report,default=str)))['history']
        self.assertEqual(h['records'][0]['routes']['component']['supporting_context'],route['supporting_context'])

    def test_exact_unit_not_double_counted(self):
        p=spec('psu',wattage=750)
        v=publish(sample('a',p,'30'))
        self.assertEqual(unit_context([unit('psu',p,confirmed=True)],v['supporting_references']),[])
