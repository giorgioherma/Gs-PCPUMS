import tempfile
import unittest
from pathlib import Path
import acquisition_bazos as bazos
import discovery_index as di
import discovery_bridge as bridge
import hybrid_storage as hs
from incremental_lookup import Lookup
from newest_overlap import collect
from fx_rates import parse_ecb
from test_hwindex import provider, entry, snapshot, CUT
from test_median_screening import LATER

def body(cc, ids, price):
    cur="Kč" if cc=="cz" else "€"
    return '<div>Zobrazeno 1-'+str(len(ids))+' inzerátů z 100</div>'+''.join(
        '<div class="inzeraty"><h2 class="inzeratynadpis"><a href="/inzerat/'+str(i)+'/gpu.php">RXT 4090</a></h2><div class="inzeratycena">'+price+' '+cur+'</div></div>' for i in ids)+'<a href="/graficka/40/">Další</a>'

class BazosProspective(unittest.TestCase):
    def test_routes_and_feed_join(self):
        for cc in ("cz","sk"):
            route=bazos.routes("bazos-"+cc,"gpu")
            page,shape=bazos.head_page(body(cc,[123,124],"2 500" if cc=="cz" else "100"),route,CUT,"fixture")
            self.assertEqual(page["status"],"complete")
            self.assertEqual(shape["parsed"],2)
            self.assertFalse(route["config"]["qualified"])
            rss=('<rss><channel><item><link>https://pc.bazos.'+cc+'/inzerat/123/gpu.php</link><pubDate>Mon, 14 Dec 2026 10:00:00 GMT</pubDate></item><item><link>https://pc.bazos.'+cc+'/inzerat/125/gpu.php</link></item></channel></rss>').encode()
            self.assertEqual(bazos.coverage(page,bazos.feed_identities(rss,route,CUT))["overlap"],1)
            bad,_=bazos.head_page(body(cc,[123,124],"2 500").replace(" Kč"," €") if cc=="cz" else body(cc,[123,124],"100").replace(" €"," Kč"),route,CUT,"fixture")
            self.assertNotIn("price",bad["observations"][0]["material"])
            with self.assertRaises(ValueError):
                bazos.feed_identities(b"<!DOCTYPE rss><rss/>",route,CUT)

    def test_real_bridge_fx_and_checkpoint_safety(self):
        route=bazos.routes("bazos-cz","gpu")
        p,_=bazos.head_page(body("cz",[123,124],"2 500"),route,CUT,"fixture")
        v=snapshot(provider(entry("gpu","RTX 4090","Grafikkarten",low="200")))
        fx=parse_ecb(b'<Envelope xmlns="http://www.ecb.int/vocabulary/2002-08-01/eurofxref"><Cube><Cube time="2026-12-14"><Cube currency="CZK" rate="25"/></Cube></Cube></Envelope>',CUT)
        with tempfile.TemporaryDirectory() as d:
            store=hs.DirectoryObjects(Path(d)/"objects")
            lookup=Lookup(Path(d)/"lookup.sqlite")
            self.addCleanup(lookup.close)
            idx=di.initialize()
            request=dict(cutoff=CUT,valuation_revision=v["revision"],fx_table=fx)
            m,_=hs.stage(idx,bridge.run(idx,v,request),store.put,store.get)
            lookup.refresh(m,store.get,None)
            actual=collect(m,store.get,lookup,route["scope"],route["config"],[p],CUT)
            self.assertEqual(actual["batch"]["status"],"partial")
            self.assertIsNone(di.advance(idx,actual["batch"])["scope_checkpoint"]["last_complete"])
            qualified=dict(route["config"],qualified=True,proof="synthetic ordering fixture ONLY")
            def pages():
                yield p
                self.fail("no historical traversal")
            out=collect(m,store.get,lookup,route["scope"],qualified,pages(),CUT)
            self.assertTrue(out["receipt"]["head_start_only"])
            staged=di.advance(idx,out["batch"])["index"]
            self.assertEqual(staged["records"],{})
            report=bridge.run(staged,v,request)
            self.assertEqual(report["hwindex_leads"],[])
            m2,_=hs.stage(staged,report,store.put,store.get,m,m["revision"])
            lookup.refresh(m2,store.get,m["revision"])
            new_page,_=bazos.head_page(body("cz",[125,123],"2 500"),route,LATER,"fixture next head")
            overlap=dict(p,request_cursor=new_page["next_cursor"],next_cursor=None,exhausted=True)
            delta=collect(m2,store.get,lookup,route["scope"],qualified,[new_page,overlap],LATER)
            self.assertEqual(delta["batch"]["status"],"complete")
            self.assertEqual([r["listing_id"] for r in delta["batch"]["observations"]],["125"])
            latest=di.advance(staged,delta["batch"])["index"]
            request=dict(request,cutoff=LATER)
            actual_report=bridge.run(latest,v,request,report)
            self.assertEqual(actual_report["counts"]["failed"],0)
            self.assertEqual(len(actual_report["hwindex_leads"]),1)
            self.assertEqual(actual_report["hwindex_leads"][0]["ask_eur"],"100.00")
            self.assertTrue(actual_report["hwindex_leads"][0]["exact_model_verification_required"])
            m3,_=hs.stage(latest,actual_report,store.put,store.get,m2,m2["revision"])
            lookup.refresh(m3,store.get,m2["revision"])
            self.assertEqual(lookup.plan(delta["batch"]["observations"],m3["revision"])["unchanged"],1)
            self.assertFalse(bridge.run(latest,v,request,actual_report)["hwindex_leads"])
