import json
import unittest
try:
    from lxml import html
except ImportError:
    html=None
import acquisition_nordic as nordic
import acquisition_techbbs as forum
import discovery_index as di
from test_hwindex import provider,entry,snapshot,CUT
from test_median_screening import observation,advance,run,detail

@unittest.skipIf(html is None,"Existing optional forum selector dependency")
class SharedHeads(unittest.TestCase):
    def test_nordic_same_id_distinct_market_and_currency(self):
        keys=[]
        for source in nordic.MARKETS:
            route=nordic.route(source)
            url="https://"+route["host"]+"/recommerce/forsale/item/123456"
            product={"@type":"Product","url":url,"name":"RTX 3090",
                     "offers":{"@type":"Offer","price":"110.50","priceCurrency":route["currency"]}}
            ld={"@type":"CollectionPage","mainEntity":{"@type":"ItemList","itemListElement":[{"@type":"ListItem","position":1,"item":product}]}}
            visible="110,50 "+("€" if route["currency"]=="EUR" else "kr")
            body='<article class="sf-search-ad"><a class="sf-search-ad-link" href="'+url+'"></a><h2 class="line-clamp-2">RTX 3090</h2><div class="text-m font-bold whitespace-nowrap"><span>'+visible+'</span></div></article><script type="application/ld+json">'+json.dumps(ld)+'</script>'
            page,shape=nordic.extract(body,route,CUT,"fixture")
            self.assertEqual(page["status"],"complete")
            self.assertEqual(shape["parsed"],1)
            row=page["observations"][0]
            self.assertEqual(row["material"]["price"],"110.50")
            i=di.identity(row["url"],row["listing_id"],row["identity_proof"])
            self.assertEqual(i["source"],route["scope"]["source"])
            keys.append(i["key"])
            self.assertFalse(route["config"]["qualified"])
            product["offers"]["priceCurrency"]="USD"
            bad=body[:body.index("<script")]+ '<script type="application/ld+json">'+json.dumps(ld)+'</script>'
            p,_=nordic.extract(bad,route,CUT,"fixture")
            self.assertNotIn("price",p["observations"][0]["material"])
        self.assertEqual(len(set(keys)),3)

    def test_c07_nordic_current_price_binding(self):
        r=nordic.route("blocket")
        u="https://"+r["host"]+"/recommerce/forsale/item/123456"
        product={"@type":"Product","url":u,"name":"RTX 3090","offers":{"@type":"Offer","price":"1500","priceCurrency":"SEK"}}
        ld={"@type":"CollectionPage","mainEntity":{"@type":"ItemList","itemListElement":[{"@type":"ListItem","position":1,"item":product}]}}
        for visible,expected in [("1,500 kr",True),("1 500 kr",True),("1 600 kr",False),("",False),("Bud 1500 kr",False)]:
            body='<article class="sf-search-ad"><a class="sf-search-ad-link" href="'+u+'"></a><h2 class="line-clamp-2">RTX 3090</h2><div class="text-m font-bold whitespace-nowrap"><span>'+visible+'</span></div><p>Shipping 1500 kr</p></article><script type="application/ld+json">'+json.dumps(ld)+'</script>'
            page,shape=nordic.extract(body,r,CUT,"fixture")
            self.assertEqual("price" in page["observations"][0]["material"],expected)
        bad=body.replace("RTX 3090</h2>","RTX 3080</h2>").replace("Bud 1500 kr","1500 kr")
        page,shape=nordic.extract(bad,r,CUT,"fixture")
        self.assertNotIn("price",page["observations"][0]["material"])
        self.assertEqual(shape["visible_title_matches"],0)

    def test_first_post_not_last_activity(self):
        r=forum.route()
        body='<div class="structItem--thread"><div class="structItem-title"><a class="labelLink" href="?prefix_id=1">Myydään</a><a href="/threads/gpu.123/latest">RTX 3090</a></div><li class="structItem-startDate"><time datetime="2026-12-14T12:00:00+0200"></time></li><time datetime="2026-12-14T15:00:00+0200"></time></div>'
        page,shape=forum.extract(body,r,CUT,"fixture")
        self.assertEqual(page["status"],"complete")
        row=page["observations"][0]
        self.assertEqual(row["listing_id"],"123")
        self.assertEqual(row["first_post_utc"],"2026-12-14T10:00:00Z")
        self.assertNotIn("price",row["material"])
        self.assertFalse(r["config"]["qualified"])

class BroadScreen(unittest.TestCase):
    def test_broad_component_exact_model_can_prioritize(self):
        v=snapshot(provider(entry("gpu-x","RTX 3090","Grafikkarten")))
        r=run(advance(di.initialize(),observation(title="RTX 3090",category_hint="misc-components",price="180",condition=None)),v)
        self.assertEqual(len(r["hwindex_leads"]),1)
        self.assertTrue(detail(r)["category_inferred_from_unambiguous_model"])
        r=run(advance(di.initialize(),observation(title="RTX 3090 + Ryzen 5 5600X",category_hint="misc-components",price="180")),v)
        self.assertFalse(r["hwindex_leads"])
