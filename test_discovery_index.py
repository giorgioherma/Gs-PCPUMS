import copy
import unittest

from discovery_index import identity, initialize, advance, verify


def row(n, **extra):
    return dict(url='https://www.bolha.com/pc/offer-oglas-'+str(n),
                retrieved_utc='2026-12-14T20:00Z', observed_utc='2026-12-14T20:00Z',
                evidence='synthetic listing observation', material={'price':'100','currency':'EUR'}) | extra


def scope(source='bolha', **extra):
    return dict(source=source,query='',category='components',filters={},sort='newest') | extra


def run(index, *rows, **extra):
    batch=dict(base_revision=index['revision'],cutoff='2026-12-14T21:00Z',
               scope=scope(),status='complete',proof='synthetic bounded traversal',
               observations=list(rows),cursor='opaque-token') | extra
    return advance(index,batch)


def ack(index, url, state='evaluated'):
    key=identity(url)['key']
    return dict(key=key,material_revision=index['records'][key]['material_revision'],
                state=state,proof='synthetic review',valuation_revision='fixture-valuation')


class IncrementalIndex(unittest.TestCase):
    def test_source_namespaced_ids_and_storefronts(self):
        for url, family, number in [
            ('https://www.bolha.com/cpu/a-oglas-16967454','bolha','16967454'),
            ('https://www.njuskalo.hr/pc/a-oglas-51361366','njuskalo','51361366'),
            ('https://www.willhaben.at/iad/kaufen-und-verkaufen/d/a-918900812/','willhaben','918900812'),
            ('https://www.kleinanzeigen.de/s-anzeige/a/3551578848-228-3072','kleinanzeigen','3551578848'),
            ('https://www.ebay.de/itm/318629537525','ebay','318629537525'),
            ('https://www.vinted.si/items/9668508158-a','vinted','9668508158'),
            ('https://pc.bazos.cz/inzerat/227721480/a.php','bazos-cz','227721480'),
            ('https://www.subito.it/informatica/a-671861138.htm','subito','671861138'),
            ('https://forum.bug.hr/forum/topic/prodaja-racunala/a/312232.aspx','bug-hr','312232')]:
            with self.subTest(url=url):
                r=identity(url)
                self.assertEqual((r['source'],r['listing_id']),(family,number))
        self.assertEqual(identity('https://www.ebay.de/itm/123')['key'],
                         identity('https://www.ebay.it/itm/a/123?track=2')['key'])
        self.assertNotEqual(identity('https://pc.bazos.cz/inzerat/123/a.php')['key'],
                            identity('https://pc.bazos.sk/inzerat/123/a.php')['key'])
        self.assertNotEqual(identity('https://a.example/offer?id=1')['key'],
                            identity('https://a.example/offer?id=2')['key'])
        with self.assertRaises(ValueError):
            identity(row(123)['url'],'124')

    def test_seed_does_not_imply_evaluated_or_checkpoint(self):
        seed=dict(schema='discovery-baseline-seed-v1',archive_revision='fixture',
                  records=[dict(source='bolha',listing_id='123',url=row(123)['url'],evidence=['old'])],
                  url_only=[])
        index=initialize(seed)
        r,=index['records'].values()
        self.assertEqual(r['state'],'pending')
        self.assertIsNone(r['first_retrieved_utc'])
        self.assertEqual(index['scopes'],{})
        verify(index)

    def test_repeated_promoted_and_lower_number_unseen(self):
        a,b=row(900),row(100)
        first=run(initialize(),a)['index']
        done=run(first,evaluations=[ack(first,a['url'])])['index']
        result=run(done,a,b,a)
        self.assertEqual(result['counts']['new'],1)
        self.assertEqual(result['counts']['unchanged'],2)
        self.assertEqual(result['pending'],[identity(b['url'])['key']])
        self.assertEqual(len(result['index']['records']),2)
        self.assertEqual(done['records'][identity(a['url'])['key']]['state'],'evaluated')

    def test_changed_material_and_missing_summary_fields(self):
        a=row(1,material={'price':'100','description':'GPU and CPU'})
        first=run(initialize(),a)['index']
        done=run(first,evaluations=[ack(first,a['url'])])['index']
        same=row(1,material={'price':'100'},observed_utc='2026-12-14T20:30Z',
                 retrieved_utc='2026-12-14T20:30Z')
        out=run(done,same)
        self.assertEqual(out['pending'],[])
        changed=row(1,material={'price':'80'},observed_utc='2026-12-14T20:40Z',
                    retrieved_utc='2026-12-14T20:40Z')
        out=run(out['index'],changed)
        self.assertEqual(out['counts']['changed'],1)
        r,=out['index']['records'].values()
        self.assertEqual(r['fields']['description']['value'],'GPU and CPU')
        self.assertEqual(r['fields']['price']['value'],'80')
        self.assertIsNone(r['evaluation'])
        with self.assertRaises(ValueError):
            run(out['index'],evaluations=[ack(first,a['url'])])

    def test_old_cache_and_unknown_age_conflict(self):
        a=row(1)
        first=run(initialize(),a)['index']
        done=run(first,evaluations=[ack(first,a['url'])])['index']
        old=row(1,material={'price':'20'},observed_utc='2026-12-13T20:00Z')
        out=run(done,old)
        self.assertEqual(out['pending'],[])
        unknown=row(1,material={'price':'20'},observed_utc=None)
        out=run(out['index'],unknown)
        r,=out['index']['records'].values()
        self.assertEqual(r['fields']['price']['value'],'100')
        self.assertEqual(r['fields']['price']['alternatives'],['20'])
        self.assertEqual(len(out['pending']),1)
        done=run(out['index'],evaluations=[ack(out['index'],a['url'])])['index']
        self.assertEqual(run(done,unknown)['pending'],[])

    def test_partial_and_failed_scope_do_not_advance(self):
        a=run(initialize(),row(1))
        first=a['scope_checkpoint']['last_complete']
        partial=run(a['index'],row(2),status='partial',cursor='not-committed',cutoff='2026-12-14T22:00Z')
        self.assertEqual(partial['scope_checkpoint']['last_complete'],first)
        self.assertEqual(len(partial['pending']),2)
        failed=run(partial['index'],status='failed',cutoff='2026-12-14T23:00Z')
        self.assertEqual(failed['scope_checkpoint']['last_complete'],first)
        other=run(failed['index'],scope=scope(category='desktops'),status='partial',cutoff='2026-12-14T23:00Z')
        self.assertIsNone(other['scope_checkpoint']['last_complete'])
        self.assertEqual(len(other['index']['scopes']),2)

    def test_new_source_and_url_resolution(self):
        a=row(1,url='https://new.example/offer?item=abc')
        first=run(initialize(),a,scope=scope('new.example'))['index']
        b=dict(a,listing_id='opaque-001',identity_proof='public metadata')
        out=run(first,b,scope=scope('new.example'))
        self.assertEqual(out['counts']['identity_resolved'],1)
        self.assertEqual(len(out['index']['records']),1)
        out=run(out['index'],a,scope=scope('new.example'))
        self.assertEqual(len(out['index']['records']),1)
        self.assertEqual(out['counts']['new'],0)

    def test_pending_failure_and_revision_guard(self):
        a=row(1)
        first=run(initialize(),a)['index']
        failed=run(first,evaluations=[ack(first,a['url'],'failed')])['index']
        self.assertEqual(len(run(failed,a)['pending']),1)
        with self.assertRaises(ValueError):
            run(failed,base_revision=first['revision'])
        bad=copy.deepcopy(failed)
        bad['records'][identity(a['url'])['key']]['fields']['price']['value']='1'
        with self.assertRaises(ValueError):
            verify(bad)
