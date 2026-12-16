import unittest
try:from lxml import html
except ImportError:html=None
import acquisition_regional as a
CUT="2026-12-16T00:00:00Z"
@unittest.skipIf(html is None,"Existing optional selector dependency")
class Regional(unittest.TestCase):
    def test_bazar(self):
        r=a.route("bazar-bg")
        body='<main><div class="listItemContainer"><a class="listItemLink listTop" data-id="123" href="/obiava-123/rtx"><div class="title"><span class="title">RTX 3090</span></div><span class="price">1 200,50<span class="currency">€</span></span><span class="date">днес</span></a></div></main>'
        p,s=a.extract(body,r,CUT,"fixture")
        self.assertEqual(s["parsed"],1);self.assertEqual(s["priced"],1);self.assertEqual(s["marked_top"],1)
        self.assertEqual(p["observations"][0]["material"]["price"],"1200.50")
        self.assertEqual(a.extract(body.replace('data-id="123"','data-id="124"'),r,CUT,"fixture")[1]["rejected"],1)
    def test_sprzedajemy_title_only(self):
        r=a.route("sprzedajemy")
        body='<article class="element"><a class="offerLink picture" href="/rtx-nr123"><img/></a><h2 class="title"><a class="offerLink" href="/rtx-nr123">RTX 3090</a></h2></article>'
        p,s=a.extract(body,r,CUT,"fixture")
        self.assertEqual(s["parsed"],1);self.assertNotIn("price",p["observations"][0]["material"])
    def test_hyperinzerce_opaque_identity(self):
        r=a.route("hyperinzerce")
        body='<div class="c-ad-list__item"><a class="c-ad-list__item-name" href="/pc-sestavy/inzerat/24565057248280804518-rtx">RTX 3090</a></div>'
        p,s=a.extract(body,r,CUT,"fixture")
        self.assertEqual(s["parsed"],1);self.assertEqual(p["observations"][0]["listing_id"],"24565057248280804518")
    def test_native_prices(self):
        self.assertEqual(a.fixed_price("1 200,50 Kč","hyperinzerce"),"1200.50")
        self.assertEqual(a.fixed_price("900 zł","sprzedajemy"),"900")
        for value in ("100","100 лв","100 € 200 €","0 €","1.000 €"):
            self.assertIsNone(a.fixed_price(value,"bazar-bg"))

    def test_sprzedajemy_bound_price(self):
        r=a.route("sprzedajemy")
        body='<article class="element"><h2 class="title"><a class="offerLink" href="/rtx-nr123">RTX 3090</a></h2><span class="price">1 200,50 zł</span><div class="price-is-negotiable">do negocjacji</div><time class="time">Dzisiaj</time></article>'
        p,s=a.extract(body,r,CUT,"fixture")
        self.assertEqual(p["observations"][0]["material"]["price"],"1200.50")
        self.assertEqual(s["date_fields"],1)
        p,s=a.extract(body.replace("1 200,50 zł","do negocjacji"),r,CUT,"fixture")
        self.assertNotIn("price",p["observations"][0]["material"])
    def test_hyperinzerce_bound_price(self):
        r=a.route("hyperinzerce")
        body='<div class="c-ad-list__item"><a class="c-ad-list__item-name" href="/pc-sestavy/inzerat/24565057248280804518-rtx">RTX 3090</a><div class="c-ad-list__item-price">12 000 Kč</div></div>'
        p,s=a.extract(body,r,CUT,"fixture")
        self.assertEqual(p["observations"][0]["material"]["price"],"12000")
        self.assertEqual(p["observations"][0]["material"]["currency"],"CZK")
        self.assertEqual(a.extract(body.replace("12 000 Kč","Dohodou"),r,CUT,"fixture")[1]["priced"],0)
