import unittest
import acquisition_c02_native as a
try:
    from lxml import html
except ImportError:
    html=None

STAMP="2026-12-16T04:45:00Z"
@unittest.skipIf(html is None,"Existing optional selector dependency")
class CountryC02(unittest.TestCase):
    def test_native_identity_and_dedup(self):
        for source,path,card in [
            ("quoka","/anzeigen/elektronik/computer/pcs/anzeige/pc/opaque123.html",'<article><a href="{path}"><h2>Gaming PC</h2></a><a href="{path}">Photo</a></article>'),
            ("hood","/i/pc-123.htm",'<div class="iProductGridItem"><a href="{path}">Photo</a><div class="iGridTitle">Gaming PC</div><div class="iPrice">900,00 €</div></div>'),
            ("hardwarehalle","/en/inserate/123-pc",'<article><a href="{path}"><h5>Gaming PC</h5><span class="price">€900.00</span></a></article>')]:
            r=a.route(source)
            body='<main>'+card.format(path=path)+card.format(path=path)+'</main>'
            p,s=a.extract(body,r,STAMP,"synthetic fixture")
            self.assertEqual(s["parsed"],1,source)
            self.assertEqual(s["priced"],0,source)
            self.assertIsNone(p["observations"][0]["observed_utc"])
            self.assertFalse(s["ordering_qualified"])
            with self.assertRaises(ValueError): a.identity("https://example.org"+path,r)
            self.assertEqual(a.extract(body,r,STAMP,"synthetic fixture"),(p,s))
    def test_price(self):
        for source,good,bad in [("hood","Sofort-Kaufen: 1.234,50 €","Gebot 12,00 €"),
                                ("quoka","Festpreis 1 234,50 EUR","VB 10 EUR"),
                                ("hardwarehalle","Buy now: €1,234.50","Current bid €10")]:
            self.assertEqual(a.fixed_price(good,source),"1234.50")
            self.assertIsNone(a.fixed_price(bad,source))
            self.assertIsNone(a.fixed_price("99 €",source))
    def test_fixed_sale_and_bid(self):
        r=a.route("hood")
        card='<div class="iProductGridItem"><a href="/i/a-1.htm">Photo</a><div class="iGridTitle">PC</div><div class="iPrice">1.234,50 €</div><span>Sofort-Kaufen</span></div>'
        p,s=a.extract('<main>'+card+'</main>',r,STAMP,"fixture")
        self.assertEqual(p["observations"][0]["material"]["price"],"1234.50")
        self.assertEqual(a.extract(card.replace("Sofort-Kaufen","Gebot"),r,STAMP,"fixture")[1]["priced"],0)
        self.assertEqual(a.extract(card.replace("Sofort-Kaufen","Sofort-Kaufen / Auktion"),r,STAMP,"fixture")[1]["priced"],0)
    def test_conflict_and_missing_title(self):
        r=a.route("hood")
        p,s=a.extract('<main><div class="iProductGridItem"><a href="/i/a-1.htm">Photo</a><div class="iGridTitle">A</div></div><div class="iProductGridItem"><a href="/i/b-1.htm">Photo</a><div class="iGridTitle">B</div></div><div class="iProductGridItem"><a href="/i/c-2.htm">Photo</a></div></main>',r,STAMP,"fixture")
        self.assertEqual(s["conflicts"],1)
        self.assertEqual(s["rejected"],1)
        self.assertEqual(p["observations"],[])
    def test_empty_and_malformed(self):
        r=a.route("quoka")
        p,s=a.extract("<main>nothing</main>",r,STAMP,"fixture")
        self.assertEqual(s["parsed"],0)
        self.assertEqual(p["status"],"partial")
        with self.assertRaises((ValueError,html.etree.ParserError)):
            a.extract("",r,STAMP,"fixture")
