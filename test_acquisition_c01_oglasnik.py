import unittest
try:from lxml import html,etree
except ImportError:html=None
import acquisition_c01_oglasnik as a
CUT="2026-12-16T00:00:00Z"
@unittest.skipIf(html is None,"Existing optional selector dependency")
class OglasnikVisibility(unittest.TestCase):
    def card(self,attr="",price="1.234,50 €"):
        return f'<div {attr}><a class="short-ad-product-hover" href="/komponente/rtx-oglas-123"><h3>RTX 3090</h3><p class="text-xl font-bold">{price}</p></a></div>'
    def test_hidden_price_not_admitted(self):
        for attr in ('hidden','aria-hidden="true"'):
            p,s=a.extract('<main>'+self.card(attr)+'</main>',a.route(),CUT,"synthetic")
            self.assertEqual(len(p["observations"]),1)
            self.assertNotIn("price",p["observations"][0]["material"])
            self.assertEqual(s["unverified_visibility_prices_suppressed"],1)
            self.assertFalse(s["browser_visibility_verified"])
    def test_visible_markup_corroboration_not_render_proof(self):
        p,s=a.extract('<main>'+self.card('hidden')+self.card()+'</main>',a.route(),CUT,"synthetic")
        self.assertEqual(len(p["observations"]),1)
        self.assertEqual(p["observations"][0]["material"]["price"],"1234.50")
        self.assertEqual(s["duplicates"],1)
        self.assertFalse(s["browser_visibility_verified"])
    def test_conflict_not_restored(self):
        p,s=a.extract('<main>'+self.card('hidden')+self.card(price="999 €")+'</main>',a.route(),CUT,"synthetic")
        self.assertEqual(s["conflicts"],1)
        self.assertFalse(p["observations"])
    def test_unknown_price_and_malformed(self):
        p,s=a.extract('<main>'+self.card(price="po dogovoru")+'</main>',a.route(),CUT,"synthetic")
        self.assertEqual(s["priced"],0)
        self.assertRaises(etree.ParserError,a.extract,"",a.route(),CUT,"synthetic")
    def test_hidden_price_descendant_not_corroboration(self):
        body='<main>'+self.card().replace('<p class=', '<p hidden class=')+'</main>'
        p,s=a.extract(body,a.route(),CUT,"synthetic")
        self.assertNotIn("price",p["observations"][0]["material"])
    def test_hidden_title_descendant_not_corroboration(self):
        body='<main>'+self.card().replace('<h3>', '<h3 aria-hidden="true">')+'</main>'
        p,s=a.extract(body,a.route(),CUT,"synthetic")
        self.assertNotIn("price",p["observations"][0]["material"])
