import unittest
try:from lxml import html
except ImportError:html=None
import acquisition_c05_lento as a
import discovery_index as di
CUT="2026-12-16T00:00:00Z"

@unittest.skipIf(html is None,"Existing optional selector dependency")
class Lento(unittest.TestCase):
    def card(self,ident="123",host="gdansk",title="RTX 3090",price="1 200,50 zł"):
        return f'<div class="tablelist-tr"><div class="desc-list-row"><a class="title-list-item" href="https://{host}.lento.pl/rtx,{ident}.html">{title}</a></div><div class="price-list-row"><span class="price-list-item">{price}</span></div></div>'
    def parse(self,*cards):
        return a.extract_pages("<main>"+"".join(cards)+"</main>",a.route(),CUT,"synthetic fixture")
    def test_native_scope_and_amount(self):
        pages,s=self.parse(self.card(),self.card("124","krakow"))
        self.assertEqual(s["parsed"],2);self.assertEqual(s["priced"],2)
        self.assertEqual(s["native_host_scopes"],2)
        for p in pages:
            self.assertEqual(p["status"],"partial")
            r=p["observations"][0]
            self.assertEqual(r["material"]["price"],"1200.50")
            self.assertEqual(r["material"]["currency"],"PLN")
            self.assertIsNone(r["observed_utc"])
            self.assertEqual(p["scope"]["source"],di.identity(r["url"],r["listing_id"],r["identity_proof"])["source"])
            ix=di.initialize()
            x=di.advance(ix,dict(base_revision=ix["revision"],cutoff=CUT,scope=p["scope"],status="partial",proof=p["proof"],observations=p["observations"]))
            self.assertIsNone(x["scope_checkpoint"]["last_complete"])
            replay=di.advance(x["index"],dict(base_revision=x["index"]["revision"],cutoff=CUT,scope=p["scope"],status="partial",proof=p["proof"],observations=p["observations"]))
            self.assertEqual(replay["counts"]["new"],0);self.assertEqual(replay["counts"]["changed"],0)
    def test_opaque_identity_and_foreign(self):
        pages,s=self.parse(self.card("000123"))
        self.assertEqual(pages[0]["observations"][0]["listing_id"],"000123")
        for u in ("https://lento.pl.evil.test/rtx,123.html","https://evil.lento.pl.evil.test/rtx,123.html","http://gdansk.lento.pl/rtx,123.html","https://gdansk.lento.pl/rtx.html"):
            with self.assertRaises(ValueError):a.identity(u,a.route())
    def test_duplicates_conflicts_and_cross_host(self):
        _,s=self.parse(self.card(),self.card())
        self.assertEqual(s["duplicate_cards"],1);self.assertEqual(s["parsed"],1)
        _,s=self.parse(self.card(),self.card(price="999 zł"))
        self.assertEqual(s["conflicting_ids"],1);self.assertEqual(s["parsed"],0)
        _,s=self.parse(self.card(),self.card(host="krakow"))
        self.assertEqual(s["cross_host_id_collisions"],1);self.assertEqual(s["parsed"],2)
    def test_unpriced_and_wanted(self):
        for price in ("0 zł","do negocjacji","1 200","20 zł + 40 zł","1 2 zł","100 zł / szt.","100 EUR"):
            pages,s=self.parse(self.card(price=price))
            self.assertEqual(s["priced"],0)
            self.assertNotIn("price",pages[0]["observations"][0]["material"])
        pages,s=self.parse(self.card(title="Kupię RTX 3090"))
        self.assertEqual(s["explicit_nonoffer_titles"],1);self.assertEqual(s["priced"],0)
    def test_wrong_and_missing_markup(self):
        with self.assertRaises(ValueError):a.extract_pages("<html><h1>403</h1></html>",a.route(),CUT,"fixture")
        with self.assertRaises(ValueError):a.extract_pages("",a.route(),CUT,"fixture")
        _,s=self.parse('<div class="tablelist-tr"><a href="/abc">not a title</a></div>')
        self.assertEqual(s["rejected"],1);self.assertEqual(s["parsed"],0)
        pages,s=self.parse(self.card().replace('</div></div>','<span class="price-list-item">400 zł</span></div></div>'))
        self.assertEqual(s["priced"],0)

    def test_repeated_price_renditions(self):
        same=self.card().replace('</span></div></div>','</span><span class="price-list-item">1200,50 zł</span></div></div>')
        pages,s=self.parse(same)
        self.assertEqual(s["price_node_counts"],{"2":1})
        self.assertEqual(s["duplicate_price_agreements"],1)
        self.assertEqual(pages[0]["observations"][0]["material"]["price"],"1200.50")
        for value in ("999 zł","do negocjacji","0 zł"):
            _,s=self.parse(same.replace("1200,50 zł",value))
            self.assertEqual(s["duplicate_price_conflicts"],1)
            self.assertEqual(s["priced"],0)
