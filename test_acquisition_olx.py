import unittest
try:
    from lxml import html
except ImportError:
    html=None
import acquisition_olx as olx
import discovery_index as di

CUT="2026-12-16T00:00:00Z"

class OLXPrices(unittest.TestCase):
    def test_desktop_category_scope(self):
        for source in ("olx-ro","olx-pt"):
            self.assertEqual(olx.route(source,"desktops",True)["scope"]["category"],"mixed-computers")
        for source in ("olx-pl","olx-bg"):
            self.assertEqual(olx.route(source,"desktops",True)["scope"]["category"],"desktop")
    def test_explicit_native_prices(self):
        for source,value,expected in [
            ("olx-pl","1 200,50 zł",("1200.50","PLN")),
            ("olx-ro","200 lei",("200","RON")),
            ("olx-ro","1 200 lei Prețul e negociabil",("1200","RON")),
            ("olx-ro","200 lei Preţul e negociabil",("200","RON")),
            ("olx-ro","€ 200",("200","EUR")),
            ("olx-bg","90.50 €",("90.50","EUR")),
            ("olx-pt","1.200,50 €",("1200.50","EUR")),
            ("olx-pl","100 zł Do negocjacji",("100","PLN"))]:
            self.assertEqual(olx.price(value,source),expected)
        for value in ("0 zł","Do negocjacji","100","100 USD","100 zł 200 zł","1 00 zł","-100 zł"):
            self.assertIsNone(olx.price(value,"olx-pl"))
        self.assertIsNone(olx.price("100 лв.","olx-bg"))
        self.assertIsNone(olx.price("1.234 €","olx-bg"))

@unittest.skipIf(html is None,"Existing optional selector dependency")
class OLXHeads(unittest.TestCase):
    def card(self,r,price,title="RTX 3090",token="Ab12",reason="organic"):
        href=f'/d/{r["kind"]}/gpu-CID99-ID{token}.html?search_reason=search%7C{reason}'
        return f'<div data-testid="l-card"><a href="{href}"><img/></a><div data-testid="ad-card-title"><a data-testid="card-title-link" href="{href}">{title}</a></div><p data-testid="ad-price">{price}</p><p data-testid="location-date">Today</p></div>'
    def test_market_identity_and_promotion_dedup(self):
        keys=[]
        for source in olx.MARKETS:
            r=olx.route(source)
            price={"PLN":"200 zł","RON":"200 lei","EUR":"200 €"}[r["currency"]]
            body=self.card(r,price,reason="promoted")+self.card(r,price)
            page,shape=olx.extract("<main>"+body+"</main>",r,CUT,"synthetic")
            self.assertEqual(page["status"],"complete")
            self.assertEqual(shape["duplicate_cards"],1)
            self.assertEqual(shape["parsed"],1)
            row=page["observations"][0]
            self.assertEqual(row["material"]["price"],"200")
            self.assertEqual(row["material"]["currency"],r["currency"])
            self.assertIsNone(row["observed_utc"])
            key=di.identity(row["url"],row["listing_id"],row["identity_proof"])["key"]
            self.assertEqual(page["promoted_keys"],[key])
            self.assertFalse(r["config"]["qualified"])
            keys.append(key)
        self.assertEqual(len(set(keys)),4)
    def test_conflicting_duplicates_and_missing_price(self):
        r=olx.route("olx-pl")
        body=self.card(r,"200 zł")+self.card(r,"300 zł")+self.card(r,"Do negocjacji",token="X")
        page,shape=olx.extract("<main>"+body+"</main>",r,CUT,"synthetic")
        self.assertEqual(page["status"],"partial")
        self.assertEqual(shape["conflicting_ids"],1)
        self.assertEqual(len(page["observations"]),2)
        self.assertTrue(all("price" not in row["material"] for row in page["observations"]))
    def test_conflicting_title_and_foreign_link(self):
        r=olx.route("olx-pl")
        body=self.card(r,"200 zł")+self.card(r,"200 zł",title="GTX 1070")
        page,shape=olx.extract("<main>"+body+"</main>",r,CUT,"synthetic")
        self.assertFalse(page["observations"])
        self.assertEqual(shape["conflicting_ids"],1)
        foreign=self.card(r,"200 zł").replace('/d/oferta/','https://www.olx.ro/d/oferta/')
        page,shape=olx.extract("<main>"+foreign+"</main>",r,CUT,"synthetic")
        self.assertFalse(page["observations"])
        self.assertEqual(shape["rejected"],1)

    def test_detail_identity_and_title_price_gate(self):
        r=olx.route("olx-pl","desktops")
        page,_=olx.extract("<main>"+self.card(r,"200 zł")+"</main>",r,CUT,"fixture")
        row=page["observations"][0]
        body=f'<html><head><link rel="canonical" href="{row["url"]}"></head><body><h2 data-testid="offer_title">RTX 3090</h2><div data-testid="ad-price-container">200 zł</div><div data-testid="ad_description">working</div></body></html>'
        d=olx.detail_page(body,r,row,CUT,"detail")
        self.assertTrue(d["price_confirmed"])
        self.assertTrue(d["title_matches_summary"])
        self.assertEqual(d["description"],"working")
        self.assertFalse(d["condition_verified"])
        self.assertFalse(olx.detail_page(body.replace("RTX 3090","GTX 1070"),r,row,CUT,"detail")["price_confirmed"])
        self.assertFalse(olx.detail_page(body.replace("200 zł","250 zł"),r,row,CUT,"detail")["price_confirmed"])
        with self.assertRaises(ValueError):olx.detail_page(body.replace("IDAb12","IDOther"),r,row,CUT,"detail")
