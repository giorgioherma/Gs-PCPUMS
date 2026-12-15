import unittest
import test_incremental_lookup as fixtures
from test_median_screening import observation, advance, run, CUT, LATER, SCOPE
import discovery_index as di
import hybrid_storage as hs
from newest_overlap import collect


class NewestOverlapTests(unittest.TestCase):
    setUp = fixtures.IncrementalLookupTests.setUp
    def config(self, qualified=True):
        return dict(mode="newest_overlap",qualified=qualified,proof="synthetic source contract")

    def page(self, rows, cursor=None, next_cursor=None, exhausted=False, status="complete", promoted=()):
        return dict(scope=SCOPE,request_cursor=cursor,next_cursor=next_cursor,exhausted=exhausted,
            status=status,proof="synthetic complete page",observations=rows,promoted_keys=list(promoted))

    def bootstrap(self):
        self.lookup.refresh(self.m,self.store.get,None)
        out=collect(self.m,self.store.get,self.lookup,SCOPE,self.config(),
            [self.page(self.rows,exhausted=True)],CUT)
        self.assertEqual(out["batch"]["status"],"complete")
        idx=di.advance(self.idx,out["batch"])["index"]
        m,_=hs.stage(idx,run(idx,self.v,self.report),self.store.put,self.store.get,self.m,self.m["revision"])
        self.lookup.refresh(m,self.store.get,self.m["revision"])
        self.idx,self.m=idx,m
        return out

    def test_promoted_anchor_delayed_new_and_clean_overlap(self):
        self.bootstrap()
        n1=observation(url="https://www.bolha.com/cpu/a-oglas-17",at=LATER)
        n2=observation(url="https://www.bolha.com/cpu/a-oglas-18",at=LATER)
        promoted=di.identity(self.rows[1]["url"])["key"]
        pages=[self.page([self.rows[1],n1,self.rows[0]],next_cursor="p2",promoted=[promoted]),
               self.page([self.rows[2],n2],cursor="p2",next_cursor="p3"),
               self.page([self.rows[3]],cursor="p3",next_cursor="p4")]
        out=collect(self.m,self.store.get,self.lookup,SCOPE,self.config(),pages,LATER)
        self.assertEqual(out["batch"]["status"],"complete")
        self.assertEqual(out["receipt"]["reason"],"previous_boundary_plus_clean_overlap")
        self.assertEqual(len(out["receipt"]["page_receipts"]),3)
        self.assertEqual(set(out["plan"]["work"].values()),{"new"})
        self.assertEqual(len(out["plan"]["work"]),2)

    def test_failure_retains_prior_boundary(self):
        self.bootstrap()
        before=self.idx["scopes"][di.scope_key(SCOPE)]["last_complete"]
        out=collect(self.m,self.store.get,self.lookup,SCOPE,self.config(),
            [self.page([self.rows[0]],next_cursor="p2"),
             self.page([],cursor="p2",status="failed")],LATER)
        self.assertEqual(out["batch"]["status"],"partial")
        after=di.advance(self.idx,out["batch"])["scope_checkpoint"]["last_complete"]
        self.assertEqual(before,after)

    def test_no_anchor_or_unqualified_never_promotes_partial(self):
        self.lookup.refresh(self.m,self.store.get,None)
        page=self.page([self.rows[0]],next_cursor="p2")
        out=collect(self.m,self.store.get,self.lookup,SCOPE,self.config(),[page],LATER)
        self.assertEqual(out["batch"]["status"],"partial")
        out=collect(self.m,self.store.get,self.lookup,SCOPE,self.config(False),
            [self.page(self.rows,exhausted=True)],LATER)
        self.assertEqual(out["batch"]["status"],"partial")
        self.assertNotIn("cursor",out["batch"])

    def test_promoted_only_anchor_and_cursor_gap(self):
        self.bootstrap()
        k=di.identity(self.rows[0]["url"])["key"]
        out=collect(self.m,self.store.get,self.lookup,SCOPE,self.config(),
            [self.page([self.rows[0]],next_cursor="p2",promoted=[k]),
             self.page([self.rows[1]],cursor="wrong",next_cursor="p3")],LATER)
        self.assertEqual(out["receipt"]["reason"],"cursor_gap_or_cycle")
        self.assertEqual(out["batch"]["status"],"partial")
        self.assertFalse(out["receipt"]["page_receipts"][0]["anchor_reached"])

    def test_prospective_start_no_historical_census_and_bounded_overlap(self):
        self.lookup.refresh(self.m,self.store.get,None)
        config = dict(self.config(), start_from_head=True)
        def pages():
            yield self.page(self.rows[:2],next_cursor="p2")
            self.fail("Historical page should not be fetched at activation")
        out = collect(self.m,self.store.get,self.lookup,SCOPE,config,pages(),CUT)
        self.assertEqual(out["batch"]["status"],"complete")
        self.assertTrue(out["receipt"]["head_start_only"])
        self.assertEqual(out["batch"]["observations"],[])
        self.assertEqual(out["plan"]["work"],{})
        idx = di.advance(self.idx,out["batch"])["index"]
        m,_ = hs.stage(idx,run(idx,self.v,self.report),self.store.put,self.store.get,self.m,self.m["revision"])
        self.lookup.refresh(m,self.store.get,self.m["revision"])
        later = observation(url="https://www.bolha.com/cpu/a-oglas-17",at=LATER)
        partial = collect(m,self.store.get,self.lookup,SCOPE,config,
            [self.page([later],next_cursor="p2")],LATER)
        self.assertEqual(partial["batch"]["status"],"partial")
        before=idx["scopes"][di.scope_key(SCOPE)]["last_complete"]
        self.assertEqual(di.advance(idx,partial["batch"])["scope_checkpoint"]["last_complete"],before)
        older = observation(url="https://www.bolha.com/cpu/a-oglas-18",at=LATER)
        def delta():
            yield self.page([later,self.rows[0]],next_cursor="p2")
            yield self.page([older,self.rows[1]],cursor="p2",next_cursor="p3")
            self.fail("Bounded prospective overlap must not trigger historical census")
        good = collect(m,self.store.get,self.lookup,SCOPE,config,delta(),LATER)
        self.assertEqual(good["receipt"]["reason"],"previous_boundary_plus_bounded_prospective_overlap")
        self.assertFalse(good["receipt"]["head_start_only"])
        self.assertEqual(good["batch"]["observations"],[later])
        self.assertEqual(good["receipt"]["admitted_rows"],1)
        self.assertEqual(partial["batch"]["observations"],[])
        missing=collect(m,self.store.get,self.lookup,SCOPE,config,
            [self.page([later],exhausted=True)],LATER)
        self.assertEqual(missing["batch"]["status"],"partial")
        self.assertEqual(missing["receipt"]["reason"],"prior_boundary_missing")
        self.assertEqual(missing["batch"]["observations"],[])

    def test_unqualified_prospective_head_cannot_advance(self):
        self.lookup.refresh(self.m,self.store.get,None)
        config = dict(self.config(False), start_from_head=True)
        out=collect(self.m,self.store.get,self.lookup,SCOPE,config,
            [self.page(self.rows[:1],next_cursor="p2")],CUT)
        self.assertEqual(out["batch"]["status"],"partial")
        self.assertNotIn("cursor",out["batch"])
