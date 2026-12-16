import unittest
try:from lxml import html
except ImportError:html=None
import acquisition_lokalnie as a
import discovery_index as di
CUT="2026-12-16T00:00:00Z"

@unittest.skipIf(html is None,"Existing optional selector dependency")
class Lokalnie(unittest.TestCase):
    def card(self,url="/oferta/rtx-3090?navCategoryId=4226",typ="buy_now",price="1 200,50 zł",title="RTX 3090"):
        return f'<article class="mlc-itembox__container"><a class="mlc-card mlc-itembox" href="{url}"><h3 class="mlc-itembox__title">{title}</h3><span class="mlc-itembox__offer-type mlc-itembox__offer-type--{typ}"></span><span class="mlc-itembox__price__offer-price">{price}</span></a></article>'
    def head(self,*cards):return '<main><div class="listing__items">'+''.join(cards)+'</div></main>'
    def test_fixed_only_and_url_identity(self):
        r=a.route()
        p,s=a.extract(self.head(self.card(),self.card("/oferta/bid","auction","900 zł")),r,CUT,"fixture")
        self.assertEqual(s["parsed"],2)
        self.assertEqual(s["priced"],1)
        self.assertEqual(p["observations"][0]["material"]["price"],"1200.50")
        self.assertNotIn("price",p["observations"][1]["material"])
        self.assertIsNone(p["observations"][0]["listing_id"])
        self.assertEqual(di.identity(p["observations"][0]["url"])["source"],"allegro-lokalnie")
        self.assertEqual(p["status"],"partial")
        self.assertEqual(a.url_identity("/oferta/abc?offerId=123",r),"https://allegrolokalnie.pl/oferta/abc?offerId=123")
    def test_dedup_and_foreign(self):
        r=a.route()
        p,s=a.extract(self.head(self.card(),self.card(),self.card("https://allegro.pl/oferta/abc")),r,CUT,"fixture")
        self.assertEqual(s["parsed"],1);self.assertEqual(s["duplicate_cards"],1);self.assertEqual(s["rejected"],1)
        p,s=a.extract(self.head(self.card(),self.card(title="different")),r,CUT,"fixture")
        self.assertEqual(s["conflicting_urls"],1);self.assertEqual(s["parsed"],0)
    def test_price_ambiguity(self):
        self.assertEqual(a.fixed_price("100 zł"),"100")
        self.assertEqual(a.fixed_price("999 ,99 zł"),"999.99")
        for value in ("100","100 EUR","100 zł 200 zł","0 zł","1 20 zł","1.000 zł","od 100 zł"):
            self.assertIsNone(a.fixed_price(value))
