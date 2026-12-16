import unittest
import discovery_index as di
import discovery_bridge as bridge
from test_median_screening import market,CPU,run,detail,CUT,LATER

URL="https://oglasnik.hr/komponente/rtx-oglas-123"
SCOPE=dict(source="oglasnik.hr",query="fixture",category="cpu",filters={},sort="unqualified")
def row(at=CUT,**mat):
    return dict(url=URL,listing_id="123",identity_proof="fixture",retrieved_utc=at,observed_utc=None,evidence="fixture "+at,material=dict(title="AMD Ryzen 5 5600X",category_hint="cpu",**mat))
def step(state,*rows,at=CUT):
    return di.advance(state,dict(base_revision=state["revision"],cutoff=at,scope=SCOPE,status="partial",proof="fixture",observations=list(rows)))

class PriceAdmission(unittest.TestCase):
    def test_withheld_retains_evidence_and_reopens(self):
        old=step(di.initialize(),row(price="50",currency="EUR",price_admission="corroborated"))["index"]
        key=di.identity(URL,"123","fixture")["key"]
        v=market(paid=[("si","SI",100,CPU)])
        self.assertIn("ask_eur",detail(run(old,v),key))
        first=step(old,row(LATER,price_admission="withheld"),at=LATER)
        new=first["index"];r=new["records"][key]
        self.assertEqual(first["counts"]["changed"],1)
        self.assertEqual(r["fields"]["price"]["value"],"50")
        self.assertFalse(di.price_admitted(r))
        self.assertNotIn("ask_eur",detail(run(new,v,at=LATER),key))
        self.assertRaises(ValueError,bridge.price_bound,r,dict(ask_eur="50",price_proof="fixture"))
        self.assertEqual(step(new,row(LATER,price_admission="withheld"),at=LATER)["counts"]["unchanged"],1)
        self.assertFalse(di.price_admitted(step(new,row(price="50",currency="EUR",price_admission="corroborated"),at=LATER)["index"]["records"][key]))
    def test_legacy_or_unmarked_is_withheld(self):
        state=step(di.initialize(),row(price="50",currency="EUR"))["index"]
        key=di.identity(URL,"123","fixture")["key"]
        self.assertFalse(di.price_admitted(state["records"][key]))
        self.assertFalse(di.price_admitted(dict(source="oglasnik.hr",fields={"price":{"value":"50"}})))
        self.assertTrue(di.price_admitted(dict(source="unrelated",fields={"price":{"value":"50"}})))
        newer=step(state,row(LATER,price="50",currency="EUR",price_admission="corroborated"),at=LATER)
        self.assertTrue(di.price_admitted(newer["index"]["records"][key]))
    def test_malformed_guard(self):
        with self.assertRaises(ValueError):step(di.initialize(),row(price_admission="corroborated"))
        with self.assertRaises(ValueError):step(di.initialize(),row(price_admission="unexpected"))

    def test_lookup_and_same_retrieval_conflict(self):
        import tempfile
        from pathlib import Path
        import hybrid_storage as hs
        from incremental_lookup import Lookup
        state=step(di.initialize(),row(price="50",currency="EUR",price_admission="corroborated"))["index"]
        key=di.identity(URL,"123","fixture")["key"]
        v=market(paid=[("si","SI",100,CPU)])
        with tempfile.TemporaryDirectory() as root:
            store=hs.DirectoryObjects(Path(root)/"objects")
            lookup=Lookup(Path(root)/"lookup.sqlite")
            try:
                m,_=hs.stage(state,run(state,v),store.put,store.get)
                lookup.refresh(m,store.get,None)
                withheld=row(LATER,price_admission="withheld")
                self.assertEqual(lookup.plan([withheld],m["revision"])["work"][key],"changed")
            finally:lookup.close()
        conflict=step(state,row(price_admission="withheld"))["index"]
        self.assertFalse(di.price_admitted(conflict["records"][key]))
