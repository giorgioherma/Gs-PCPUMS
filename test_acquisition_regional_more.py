import json,unittest
try:from lxml import html
except ImportError:html=None
import acquisition_regional_more as a
CUT="2026-12-16T00:00:00Z"
@unittest.skipIf(html is None,"Existing optional selector dependency")
class RegionalMore(unittest.TestCase):
    def head(self,pp,body):
        return '<main><script id="__NEXT_DATA__" type="application/json">'+json.dumps({"props":{"pageProps":pp}})+'</script>'+body+'</main>'
    def test_custojusto_binding(self):
        r=a.route("custojusto");url="/lisboa/informatica/componentes/rtx-123"
        row=dict(listID=123,url=url,title="RTX 3090",price=350)
        body=f'<article><a href="{url}"><h2>RTX 3090</h2></a><h5>350 €</h5></article>'
        p,s=a.extract(self.head({"listItems":[row]},body),r,CUT,"fixture")
        self.assertEqual(s["parsed"],1);self.assertEqual(s["priced"],1)
        row["price"]=351
        self.assertEqual(a.extract(self.head({"listItems":[row]},body),r,CUT,"fixture")[1]["price_conflicts"],1)
        row["listID"]=124
        self.assertEqual(a.extract(self.head({"listItems":[row]},body),r,CUT,"fixture")[1]["parsed"],0)
    def test_donedeal_price_and_spotlight(self):
        r=a.route("donedeal");url="/pc-for-sale/rtx/123"
        row=dict(id=123,relativeUrl=url,title="RTX 3090",priceInfo=dict(priceInEuro=1200,priceOnRequest=False))
        body=f'<article><h3 class="SearchCard-styled__Title-sc-f3d589c7-6"><a class="SearchCard-styled__StretchedLink-sc-f3d589c7-5" href="{url}">RTX 3090</a></h3><div class="Price-styled__Price-sc-a8cc31d3-3">€1,200</div><span class="Price-styled__OldPrice-sc-a8cc31d3-5">€2,000</span></article>'
        p,s=a.extract(self.head({"ads":[],"spotlights":[row]},body),r,CUT,"fixture")
        self.assertEqual(s["parsed"],1);self.assertEqual(s["marked_promoted"],1);self.assertEqual(s["priced"],1)
        row["priceInfo"]["priceOnRequest"]=True
        self.assertEqual(a.extract(self.head({"ads":[row]},body),r,CUT,"fixture")[1]["priced"],0)
    def test_oglasnik_native_card(self):
        r=a.route("oglasnik")
        body='<main><div hidden><a class="short-ad-product-hover" href="/komponente/rtx-oglas-123"><h3>RTX 3090</h3><p class="text-xl font-bold">1.234,50 €</p></a></div></main>'
        p,s=a.extract(body,r,CUT,"fixture")
        self.assertEqual(s["parsed"],1);self.assertEqual(s["hidden_server_cards"],1)
        self.assertEqual(p["observations"][0]["material"]["price"],"1234.50")
        self.assertEqual(a.extract(body.replace("1.234,50 €","po dogovoru"),r,CUT,"fixture")[1]["priced"],0)
    def test_ambiguous_prices(self):
        for source,value in [("donedeal","€1,20"),("oglasnik","1.20 €"),("custojusto","1 20 €"),("custojusto","€100 €200")]:
            self.assertIsNone(a.amount(value,source))
