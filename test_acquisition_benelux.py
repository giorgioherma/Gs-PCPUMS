import json,unittest
try:from lxml import html
except ImportError:html=None
import acquisition_benelux as a
import discovery_index as di

CUT="2026-12-16T00:00:00Z"
@unittest.skipIf(html is None,"Existing optional selector dependency")
class Benelux(unittest.TestCase):
    def fixture(self,r,ident="m123",shown="RTX 3090",title="RTX 3090",cents=35000,price="€ 350,00"):
        url="/v/cat/sub/"+ident+"-gpu"
        raw=dict(itemId=ident,vipUrl=url,title=title,priceInfo=dict(priceCents=cents,priceType="FIXED"))
        return raw,f'<div class="hz-Listing-listview-content--desktop"><a href="{url}"></a><span class="ListingTitle_hz-Listing-title-new__nbyD0">{shown}</span><span class="ListingPrice_hz-Listing-price__p3UvB">{price}</span></div>'
    def head(self,items,cards):
        j={"props":{"pageProps":{"searchRequestAndResponse":{"listings":items}}}}
        return '<main><script id="__NEXT_DATA__" type="application/json">'+json.dumps(j)+'</script>'+''.join(cards)+'</main>'
    def test_native_visible_identity_and_price_shape(self):
        keys=[]
        for source in a.MARKETS:
            r=a.route(source)
            item,card=self.fixture(r)
            p,s=a.extract(self.head([item],[card,card]),r,CUT,"fixture")
            self.assertEqual(p["status"],"partial")
            self.assertEqual(s["parsed"],1)
            self.assertEqual(s["price_agreements"],1)
            row=p["observations"][0]
            self.assertEqual(row["material"]["price"],"350.00")
            self.assertEqual(row["material"]["currency"],"EUR")
            self.assertIsNone(row["observed_utc"])
            keys.append(di.identity(row["url"],row["listing_id"],row["identity_proof"])["key"])
        self.assertEqual(len(set(keys)),2)
        self.assertEqual(keys[1],keys[2])
        self.assertNotEqual(keys[0],keys[1])
    def test_belgian_scope_replay(self):
        state=di.initialize()
        scopes=[]
        for source in ("2dehands","2ememain"):
            r=a.route(source)
            item,card=self.fixture(r)
            p,s=a.extract(self.head([item],[card]),r,CUT,"fixture")
            scopes.append(di.scope_key(p["scope"]))
            result=di.advance(state,dict(base_revision=state["revision"],cutoff=CUT,
                scope=p["scope"],status="partial",proof="fixture",observations=p["observations"]))
            state=result["index"]
        self.assertEqual(len(state["records"]),1)
        self.assertEqual(result["counts"]["unchanged"],1)
        self.assertNotEqual(scopes[0],scopes[1])
        self.assertEqual(di.identity("https://www.2ememain.be/other?x=1")["source"],"www.2ememain.be")
        with self.assertRaises(ValueError):
            di.identity("https://www.2dehands.be/v/cat/sub/m123-test","m999","fixture")
    def test_missing_dom_and_conflicting_title(self):
        r=a.route("marktplaats")
        item,card=self.fixture(r,shown="GTX 1070")
        p,s=a.extract(self.head([item],[card]),r,CUT,"fixture")
        self.assertEqual(s["parsed"],0)
        p,s=a.extract(self.head([item],[]),r,CUT,"fixture")
        self.assertEqual(s["unbound_structured"],1)
    def test_nonfixed_and_cents_disagreement(self):
        r=a.route("2dehands")
        item,card=self.fixture(r,cents=35001)
        p,s=a.extract(self.head([item],[card]),r,CUT,"fixture")
        self.assertEqual(s["price_conflicts"],1)
        self.assertNotIn("price",p["observations"][0]["material"])
        self.assertIsNone(a.price("Bieden"))
        self.assertIsNone(a.price("€ 0,00"))
        self.assertIsNone(a.price("€ 3.50,00"))
        self.assertEqual(str(a.price("€ 1.234,50")),"1234.50")

    def test_numeric_bid_not_fixed_asking_price(self):
        r=a.route("2dehands")
        item,card=self.fixture(r)
        for typ in ("MIN_BID","FAST_BID","SEE_DESCRIPTION","UNVERIFIED"):
            item["priceInfo"]["priceType"]=typ
            p,s=a.extract(self.head([item],[card]),r,CUT,"fixture")
            self.assertNotIn("price",p["observations"][0]["material"])
            self.assertEqual(s["price_agreements"],1)
            self.assertEqual(s["priced"],0)
