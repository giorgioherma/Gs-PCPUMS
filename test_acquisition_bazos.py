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


    def test_windowed_feed_checkpoint_and_price_lookup(self):
        route=bazos.routes("bazos-sk","gpu")
        def feed(ids, at, date):
            from xml.sax.saxutils import escape
            raw=("<rss><channel>"+"".join(
                "<item><title>RXT 4090</title><link>https://pc.bazos.sk/inzerat/"+str(i)+"/gpu.php</link><pubDate>"+escape(date)+"</pubDate></item>" for i in ids)+"</channel></rss>").encode()
            return bazos.feed_identities(raw,route,at)
        date="Mon, 14 Dec 2026 10:00:00 GMT"
        p,shape=bazos.feed_page(feed([123,124],CUT,date),route,CUT,"fixture")
        self.assertEqual(p["status"],"complete")
        self.assertEqual(shape["unpriced"],2)
        html,_=bazos.head_page(body("sk",[123,124],"100"),route,CUT,"fixture")
        joined,shape=bazos.feed_page(feed([123,124],CUT,date),route,CUT,"fixture",html)
        self.assertEqual(shape["price_joined"],2)
        v=snapshot(provider(entry("gpu","RTX 4090","Grafikkarten",low="200")))
        qualified=dict(route["feed_config"],qualified=True,proof="synthetic feed qualification only")
        with tempfile.TemporaryDirectory() as d:
            store=hs.DirectoryObjects(Path(d)/"objects")
            lookup=Lookup(Path(d)/"lookup.sqlite")
            try:
                idx=di.initialize()
                req=dict(cutoff=CUT,valuation_revision=v["revision"])
                m,_=hs.stage(idx,bridge.run(idx,v,req),store.put,store.get)
                lookup.refresh(m,store.get,None)
                activation=collect(m,store.get,lookup,route["feed_scope"],qualified,[p],CUT)
                self.assertEqual(activation["batch"]["observations"],[])
                self.assertEqual(activation["batch"]["cursor"]["feed_event_high_watermark"],"2026-12-14T10:00:00Z")
                idx2=di.advance(idx,activation["batch"])["index"]
                report=bridge.run(idx2,v,req)
                m2,_=hs.stage(idx2,report,store.put,store.get,m,m["revision"])
                lookup.refresh(m2,store.get,m["revision"])
                # New ID after a known ID at the same timestamp must not be missed.
                p2,_=bazos.feed_page(feed([123,125,124],LATER,date),route,LATER,"fixture")
                delta=collect(m2,store.get,lookup,route["feed_scope"],qualified,[p2],LATER)
                self.assertEqual(delta["batch"]["status"],"complete")
                self.assertEqual([x["listing_id"] for x in delta["batch"]["observations"]],["125"])
                idx3=di.advance(idx2,delta["batch"])["index"]
                result=bridge.run(idx3,v,dict(req,cutoff=LATER),report)
                self.assertEqual(result["counts"]["detail_priority"],1)
                self.assertEqual(result["hwindex_leads"],[])
                self.assertTrue(next(iter(result["results"].values()))["detail_screen"]["price_lookup_required"])
                gap,_=bazos.feed_page(feed([999],LATER,date),route,LATER,"fixture")
                bad=collect(m2,store.get,lookup,route["feed_scope"],qualified,[gap],LATER)
                self.assertEqual(bad["batch"]["status"],"partial")
                self.assertEqual(bad["batch"]["observations"],[])
            finally:lookup.close()


    def test_native_rss_price_format_and_html_title_boundary(self):
        for raw,cc,title,price in (
            ("GTX 1650 OC (4 GB): 1 100","cz","GTX 1650 OC (4 GB)","1100"),
            ("RTX 3080 TI 12GB: 8\u00a0000","cz","RTX 3080 TI 12GB","8000"),
            ("GTX 1070 8GB: 110","sk","GTX 1070 8GB","110"),
            ("GPU: 90,50","sk","GPU","90.50"),
            ("GPU: Dohodou","cz","GPU",None),
            ("GPU: V texte","sk","GPU",None),
            ("GPU: 0","sk","GPU",None),
            ("GPU: 12 34","sk","GPU: 12 34",None),
            ("GPU: 90 Kč","sk","GPU: 90 Kč",None),
            ("RTX 4090","sk","RTX 4090",None)):
            result=bazos.split_feed_title(raw,cc)
            self.assertEqual(result[:2],(title,price),raw)
        route=bazos.routes("bazos-sk","gpu")
        html=body("sk",[123],"110").replace("</h2>","</h2> - [15.12. 2026] unrelated 3080")
        p,_=bazos.head_page(html,route,CUT,"fixture")
        self.assertEqual(p["observations"][0]["material"]["title"],"RXT 4090")
        raw=b'<rss><channel><item><title>RXT 4090: 110</title><link>https://pc.bazos.sk/inzerat/123/gpu.php</link><pubDate>Mon, 14 Dec 2026 10:00:00 GMT</pubDate></item></channel></rss>'
        feed=bazos.feed_identities(raw,route,CUT)
        only,shape=bazos.feed_page(feed,route,CUT,"fixture")
        self.assertEqual(only["observations"][0]["material"]["price"],"110")
        both,shape=bazos.feed_page(feed,route,CUT,"fixture",p)
        self.assertEqual(shape["price_confirmed"],1)
        conflicting,_=bazos.head_page(body("sk",[123],"120"),route,CUT,"fixture")
        both,shape=bazos.feed_page(feed,route,CUT,"fixture",conflicting)
        self.assertEqual(shape["price_conflicts"],1)
        self.assertNotIn("price",both["observations"][0]["material"])


    def test_title_anchor_selection_ignores_empty_photo_link(self):
        route=bazos.routes("bazos-sk","gpu")
        html='<div>Zobrazeno 1-1 inzerátů z 100</div><div class="inzeraty"><div class="inzeratynadpis"><a href="/inzerat/123/gpu.php"><img src="photo.jpg"></a><h2><a href="/inzerat/123/gpu.php">GTX 1070 8GB</a></h2> - [15.12. 2026] Description RTX 3080</div><div class="inzeratycena">110 €</div></div><a href="/graficka/40/">Další</a>'
        p,shape=bazos.head_page(html,route,CUT,"fixture")
        self.assertEqual(shape["parsed"],1)
        self.assertEqual(p["observations"][0]["material"]["title"],"GTX 1070 8GB")
        self.assertEqual(p["observations"][0]["material"]["price"],"110")


    def test_detail_labeled_price_and_identity(self):
        route=bazos.routes("bazos-sk","gpu")
        p,_=bazos.head_page(body("sk",[123],"110"),route,CUT,"fixture")
        expected=p["observations"][0]
        html='<h1 class="nadpisdetail">RXT 4090</h1><div class="popisdetail">Tested GPU. <span class="teldetail">Contact widget</span></div><table><tr><td>Model:</td><td>4090</td></tr><tr><td>Cena:</td><td><b>110 €</b></td></tr></table><div class="inzeratycena">999 €</div>'
        result=bazos.detail_page(html,route,expected["url"],expected,LATER,"detail fixture")
        self.assertTrue(result["price_confirmed"])
        self.assertFalse(result["condition_verified"])
        self.assertFalse(result["availability_verified"])
        self.assertEqual(result["description"],"Tested GPU.")
        self.assertEqual(result["price"],"110")
        different=bazos.detail_page(html.replace("110 €","120 €"),route,expected["url"],expected,LATER,"fixture")
        self.assertEqual(different["price_status"],"differs_from_summary")
        self.assertTrue(different["requires_reconciliation"])
        self.assertFalse(different["price_confirmed"])
        for bad in (html.replace("110 €","Dohodou"),html.replace("110 €","110 Kč"),html.replace("Cena:","Other:")):
            result=bazos.detail_page(bad,route,expected["url"],expected,LATER,"fixture")
            self.assertIsNone(result["price"])
            self.assertFalse(result["price_confirmed"])
        with self.assertRaises(ValueError):
            bazos.detail_page(html,route,expected["url"].replace("/123/","/124/"),expected,LATER,"fixture")
        self.assertFalse(bazos.detail_page(html.replace("RXT 4090","RTX 4080"),route,expected["url"],expected,LATER,"fixture")["price_confirmed"])


    def test_native_pc_feed_description_without_extra_request(self):
        route=bazos.routes("bazos-sk","desktop")
        raw=b'<rss><channel><item><title>Gaming PC: 450</title><link>https://pc.bazos.sk/inzerat/123/pc.php</link><pubDate>Mon, 14 Dec 2026 10:00:00 GMT</pubDate><description><![CDATA[<p>Ryzen 5 5600X + RTX 3090</p><p>DDR4 32GB, B550</p><script>hidden</script><img src="https://invalid.example/photo.jpg">contact: user@example.invalid]]></description></item></channel></rss>'
        feed=bazos.feed_identities(raw,route,CUT)
        page,shape=bazos.feed_page(feed,route,CUT,"fixture")
        d=page["observations"][0]["material"]["description"]
        self.assertIn("Ryzen 5 5600X + RTX 3090",d)
        self.assertIn("DDR4 32GB",d)
        self.assertNotIn("hidden",d)
        self.assertNotIn("user@example.invalid",d)
        self.assertNotIn("https://",d)
        self.assertEqual(shape["descriptions_present"],1)
        self.assertEqual(page["observations"][0]["material"]["price"],"450")
        v=snapshot(provider(entry("cpu-x","Ryzen 5 5600X","Prozessoren",median="100",low="80",high="120"),
                            entry("gpu-x","RTX 3090","Grafikkarten",median="300",low="200",high="350"),
                            entry("ram","DDR4 32 GB","Arbeitsspeicher",median="60",low="40",high="70"),
                            entry("mb","Mainboard AM4 B550","Mainboards",median="80",low="60",high="90")))
        idx=di.initialize()
        idx=di.advance(idx,dict(base_revision=idx["revision"],cutoff=CUT,scope=route["feed_scope"],
                      status="partial",proof="fixture",observations=page["observations"]))["index"]
        result=bridge.run(idx,v,dict(cutoff=CUT,valuation_revision=v["revision"]))
        self.assertEqual(len(result["hwindex_leads"]),1)
        self.assertTrue(next(iter(result["results"].values()))["detail_screen"]["hwindex_pc_context"]["supporting_groups_triggered_review"])
        gpu=bazos.routes("bazos-sk","gpu")
        p,_=bazos.feed_page(bazos.feed_identities(raw,gpu,CUT),gpu,CUT,"fixture")
        self.assertNotIn("description",p["observations"][0]["material"])
