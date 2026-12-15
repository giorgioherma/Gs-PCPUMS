import tempfile
import unittest
from pathlib import Path
import discovery_index as di
import hybrid_storage as hs
from incremental_lookup import Lookup
from test_median_screening import observation, advance, run, market, CPU, CUT, LATER


class IncrementalLookupTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store=hs.DirectoryObjects(Path(self.temp.name)/"objects")
        self.lookup=Lookup(Path(self.temp.name)/"lookup.sqlite")
        self.addCleanup(self.lookup.close)
        self.v=market(paid=[("si","SI",100,CPU)])
        self.rows=[observation(url=f"https://www.bolha.com/cpu/a-oglas-{i}",observed=CUT)
                   for i in range(1000,1160)]
        self.idx=advance(di.initialize(),*self.rows)
        self.report=run(self.idx,self.v)
        self.m,_=hs.stage(self.idx,self.report,self.store.put,self.store.get)

    def test_selective_planning_and_refresh(self):
        initial=self.lookup.refresh(self.m,self.store.get,None)
        self.assertEqual(initial["rows_inserted"],160)
        new=observation(url="https://www.bolha.com/cpu/a-oglas-17",at=LATER,observed=LATER)
        changed=dict(self.rows[1],retrieved_utc=LATER,observed_utc=LATER,
                     material=dict(self.rows[1]["material"],price="25"))
        out=self.lookup.plan([self.rows[0],changed,new],self.m["revision"])
        self.assertEqual(out["unchanged"],1)
        self.assertEqual(set(out["work"].values()),{"new","changed"})
        self.assertEqual(len(out["work"]),2)
        idx=advance(self.idx,changed,new,at=LATER)
        report=run(idx,self.v,self.report,at=LATER)
        m,_=hs.stage(idx,report,self.store.put,self.store.get,self.m,self.m["revision"])
        calls=[]
        def get(locator):
            calls.append(locator)
            return self.store.get(locator)
        stats=self.lookup.refresh(m,get,self.m["revision"])
        self.assertEqual(stats["shards_read"],len(calls))
        self.assertLess(stats["shards_read"],initial["shards_read"])
        self.assertEqual(self.lookup.plan([changed,new],m["revision"])["unchanged"],2)
        same=self.lookup.refresh(m,get,m["revision"])
        self.assertEqual(same["shards_read"],0)

    def test_stale_and_interrupted_refresh(self):
        self.lookup.refresh(self.m,self.store.get,None)
        with self.assertRaisesRegex(ValueError,"Stale"):
            self.lookup.refresh(self.m,self.store.get,None)
        changed=observation(url="https://www.bolha.com/cpu/a-oglas-17",at=LATER,observed=LATER)
        idx=advance(self.idx,changed,at=LATER)
        m,_=hs.stage(idx,run(idx,self.v,self.report,at=LATER),self.store.put,self.store.get,self.m,self.m["revision"])
        with self.assertRaises(OSError):
            self.lookup.refresh(m,lambda x: (_ for _ in ()).throw(OSError("fixture failure")),self.m["revision"])
        self.assertEqual(self.lookup.revision(),self.m["revision"])
        self.assertEqual(self.lookup.plan([changed],self.m["revision"])["work"].popitem()[1],"new")

    def test_older_and_unknown_age(self):
        self.lookup.refresh(self.m,self.store.get,None)
        row=self.rows[0]
        older=dict(row,observed_utc="2026-12-13T00:00Z",material={"price":"20"})
        uncertain=dict(row,observed_utc=None,material={"price":"20"})
        self.assertEqual(self.lookup.plan([older],self.m["revision"])["unchanged"],1)
        self.assertEqual(list(self.lookup.plan([uncertain,row],self.m["revision"])["work"].values()),["changed"])
