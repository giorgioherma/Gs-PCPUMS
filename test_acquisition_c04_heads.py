import json
import unittest
try:
    from lxml import html
except ImportError:
    html = None
import acquisition_c04_heads as a
import discovery_index as di

CUT = "2026-12-16T00:00:00Z"


@unittest.skipIf(html is None, "Existing optional lxml dependency")
class CountryC04(unittest.TestCase):
    def extract(self, source, body):
        return a.extract("<main>"+body+"</main>", a.route(source), CUT, "synthetic fixture")

    def olux(self, ident="123", title="RTX 3060", price="350 €"):
        return f'<div class="listing-card"><a class="group block space-y-2" href="/fr/electronique/test-{ident}"><p class="absolute bottom-2 left-3 z-30 text-base font-text font-bold text-white">{price}</p><h3>{title}</h3></a></div>'

    def test_strict_currency_and_nonfixed(self):
        for value in ("Bieden", "350 € à discuter", "350-400 €", "350 € + 10 €", "0 €", "3.50 €", "350", "350 USD", "€ 1 23", "€ -350"):
            self.assertIsNone(a.eur_amount(value), value)
        for value, expected in (("350 €","350"),("€ 1.234,50","1234.50"),("1\u202f234,50 EUR","1234.50")):
            self.assertEqual(a.eur_amount(value), expected)

    def test_olux_dedup_and_replay(self):
        p,s = self.extract("olux", self.olux()+self.olux()+self.olux("124","PC", "à discuter"))
        self.assertEqual((s["cards"],s["parsed"],s["duplicates"],s["priced"]),(3,2,1,1))
        self.assertEqual(p["status"],"partial")
        self.assertEqual(p["observations"][0]["material"]["price"],"350")
        self.assertNotIn("price",p["observations"][1]["material"])
        self.assertIsNone(p["observations"][0]["observed_utc"])
        i = di.initialize()
        def advance(i):
            return di.advance(i,dict(base_revision=i["revision"],cutoff=CUT,scope=p["scope"],status=p["status"],proof=p["proof"],observations=p["observations"]))
        v = advance(i)
        self.assertEqual(v["counts"]["new"],2)
        self.assertIsNone(v["scope_checkpoint"]["last_complete"])
        w = advance(v["index"])
        self.assertEqual(w["counts"]["unchanged"],2)
        self.assertEqual(w["counts"]["changed"],0)

    def test_olux_conflict_and_foreign(self):
        p,s = self.extract("olux", self.olux()+self.olux(price="400 €")+self.olux("124").replace('href="/fr/','href="https://elsewhere.test/fr/'))
        self.assertEqual(s["conflicts"],1)
        self.assertEqual(s["rejected"],1)
        self.assertEqual(p["observations"],[])

    def test_olux_missing_price_and_ambiguous_link(self):
        p,s = self.extract("olux", self.olux().replace("text-white","text-black"))
        self.assertEqual(s["parsed"],1)
        self.assertEqual(s["priced"],0)
        p,s = self.extract("olux", self.olux().replace("</div>",'<a href="/fr/electronique/another-999">different</a></div>'))
        self.assertEqual(s["parsed"],0)

    def test_paruvendu_visible_title_and_bound_price(self):
        c='<div class="debarras-annonce"><a href="/annonces/high-tech/pc/1234A1KBMUMI000" title="PC Ryzen à Paris"><img alt="PC Ryzen - Paris"></a><a class="flex-1 overflow-hidden" href="/annonces/high-tech/pc/1234A1KBMUMI000"><div class="text-red border-red font-medium"><div>350 €</div></div><div><span class="px-2 text-black">Paris</span><p class="text-justify"><span class="font-semibold block">PC Ryzen</span> Description 100 €</p></div></a></div>'
        p,s = self.extract("paruvendu",c+c)
        self.assertEqual((s["parsed"],s["duplicates"],s["title_attribute_matches"],s["priced"]),(1,1,2,1))
        self.assertEqual(p["observations"][0]["listing_id"],"1234A1KBMUMI000")
        self.assertEqual(p["observations"][0]["material"]["title"],"PC Ryzen")
        self.assertEqual(p["observations"][0]["material"]["price"],"350")
        self.assertEqual(s["price_candidate_shapes"],{"div.:explicit_eur":2})
        p,s = self.extract("paruvendu",c.replace(">PC Ryzen</span>",">Other</span>"))
        self.assertEqual(s["rejected"],1)
        self.assertEqual(s["parsed"],0)
        p,s = self.extract("paruvendu",c.replace("350 €","350 € à discuter"))
        self.assertEqual(s["parsed"],1)
        self.assertEqual(s["priced"],0)
        p,s = self.extract("paruvendu",c.replace("<div>350 €</div>","<div>350 €</div> + shipping"))
        self.assertEqual(s["parsed"],1)
        self.assertEqual(s["priced"],0)

    def vavato(self, titles=("PC",), ids=("A1-123-4",), bid=100):
        items=[dict(displayId=i,title=t,currentBidAmount=bid) for t,i in zip(titles,ids)]
        js=json.dumps(dict(props=dict(pageProps=dict(lotsData=dict(results=items)))))
        return '<script id="__NEXT_DATA__">'+js+'</script>'+''.join(f'<li><a class="heading-6 line-clamp-2" href="/fr/l/pc-{i}">{t}</a></li>' for t,i in zip(titles,ids))

    def test_auction_bid_is_not_ask(self):
        p,s=self.extract("vavato",self.vavato())
        self.assertEqual((s["parsed"],s["structured_rows"],s["current_bid_fields"],s["priced"]),(1,1,1,0))
        self.assertIn("Auction lot",p["observations"][0]["material"]["terms"])
        self.assertNotIn("price",p["observations"][0]["material"])

    def test_auction_unbound_malformed_and_conflict(self):
        p,s=self.extract("vavato",self.vavato().replace('>PC</a>','>Other</a>'))
        self.assertEqual((s["parsed"],s["rejected"]),(0,1))
        p,s=self.extract("vavato",self.vavato().replace("heading-6","unknown"))
        self.assertEqual((s["parsed"],s["unbound"]),(0,1))
        with self.assertRaises(ValueError):
            self.extract("vavato",'<script id="__NEXT_DATA__">{bad}</script>')
        with self.assertRaises(ValueError):
            self.extract("vavato",'<div>challenge page</div>')

    def test_identity_scope_and_malformed_head(self):
        r=a.route("paruvendu")
        with self.assertRaises(ValueError):
            a.identity("/annonces/high-tech/pc/abc",r)
        with self.assertRaises(ValueError):
            a.identity("http://www.paruvendu.fr/annonces/high-tech/pc/123A1",r)
        p,s=self.extract("olux","<div>unexpected page</div>")
        self.assertEqual(s["parsed"],0)
        self.assertEqual(p["status"],"partial")
        with self.assertRaises(KeyError):
            a.route("leboncoin")
