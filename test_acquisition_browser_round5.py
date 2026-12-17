"""Small synthetic fixtures, no marketplace traffic or captured seller data."""
import json
import unittest
from unittest.mock import patch
import acquisition_hourly_readers as readers
import acquisition_browser_round5 as r

AT = "2026-12-17T00:00:00Z"


def page(markup):
    return '<html><meta charset="utf-8"><body>'+markup+'</body></html>'


def script(data, kind="application/json", id="__NEXT_DATA__"):
    return '<script type="'+kind+'" id="'+id+'">'+json.dumps(data,ensure_ascii=False)+'</script>'


def klein(ident="123", price="1.200,50 € VB", title="GPU", data_id=None):
    url="/s-anzeige/gpu/"+ident+"-225-123"
    return '<article data-adid="'+(data_id or ident)+'" data-href="'+url+'"><h3><a href="'+url+'">'+title+'</a></h3><p class="text-title3">'+price+'</p><p><del>999 €</del></p></article>'


def klein_page(*cards):
    return page('<ul id="srchrslt-adtable">'+''.join(cards)+'</ul>')


class Round5(unittest.TestCase):
    def assert_row(self, source, markup, ident, price, currency="EUR"):
        with patch.object(readers.dispatch,"parse") as dispatch:
            receipt=readers.read_saved(source,markup.encode(),AT)
            dispatch.assert_not_called()
        self.assertTrue(receipt["offline_only"])
        self.assertFalse(receipt["enabled"])
        self.assertEqual(len(receipt["listings"]),1)
        item=receipt["listings"][0]
        self.assertEqual((item["listing_id"],item["title"],item["price"],item["currency"]),(ident,"GPU",price,currency if price else None))
        return item

    def test_kleinanzeigen(self):
        self.assert_row("kleinanzeigen",klein_page(klein()),"123","1200.50")
        self.assertFalse(r.extract(klein_page(klein(data_id="999")),"kleinanzeigen")[0])

    def test_duplicate_prices_fail_closed(self):
        rows, stats=r.extract(klein_page(klein(price="100 €"),klein(price="VB"),klein(price="200 €")),"kleinanzeigen")
        self.assertEqual(rows,[])
        self.assertEqual(stats["conflicts"],1)
        rows,_=r.extract(klein_page(klein(price="100 €"),klein(price="VB")),"kleinanzeigen")
        self.assertEqual(len(rows),1)
        self.assertIsNone(rows[0]["price"])

    def test_adverts(self):
        url="/desktops/gpu/123"
        card='<div class="sr-grid-cell"><button data-ad-id="123"></button><div class="title"><a href="'+url+'">GPU</a></div><div class="price"><a href="'+url+'">€1,200</a></div></div>'
        self.assert_row("adverts-ie",page(card),"123","1200")
        self.assertFalse(r.extract(page(card.replace('data-ad-id="123"','data-ad-id="456"')),"adverts-ie")[0])

    def test_car_gr(self):
        self.assert_row("car-gr",page('<a href="/xyma/view/123-gpu"><h3>GPU</h3><span class="text-xl font-bold">500 €</span></a>'),"123","500")

    def test_hardverapro(self):
        c='<li data-uadid="123" class="media"><h1><a href="/apro/gpu/friss.html">GPU</a></h1><div class="uad-price">120 000 Ft</div><div class="uad-price">120 000 Ft</div></li>'
        self.assert_row("hardverapro",page(c),"123","120000","HUF")
        self.assert_row("hardverapro",page(c.replace('class="media"','class="media uad-status-iced"')),"123",None)
        self.assert_row("hardverapro",page(c.replace('120 000 Ft</div></li>','130 000 Ft</div></li>')),"123",None)

    def test_index(self):
        self.assert_row("index-oglasi",page('<a data-ad-id="uuid" href="/oglasi/informatika/pc-racunala/oglas/gpu/123" title="GPU"><h3>GPU</h3><span class="font-bold text-brand">100 €</span><span class="line-through">200 €</span></a>'),"123","100")

    def test_leboncoin(self):
        c='<article aria-label="GPU"><a href="/ad/ordinateurs/123"></a></article>'
        ad=dict(list_id=123,status="active",ad_type="offer",url="https://www.leboncoin.fr/ad/ordinateurs/123",subject="GPU",price=[120],price_cents=12000)
        def doc():
            return page(c+script({"props":{"pageProps":{"searchData":{"ads":[ad]}}}}))
        self.assert_row("leboncoin",doc(),"123","120")
        ad["price_cents"]=15000
        self.assert_row("leboncoin",doc(),"123",None)
        ad["status"]="sold"
        self.assertFalse(r.extract(doc(),"leboncoin")[0])

    def test_markt(self):
        self.assert_row("markt-de",page('<li id="markt_result_abcdef01"><h2><a href="/gpu/a/abcdef01/?geoUrlId=berlin">GPU</a></h2><div class="clsy-c-result-list-item__price-amount">20 €</div><div class="clsy-c-result-list-item__price-label">VB</div></li>'),"abcdef01","20")

    def test_njuskalo(self):
        self.assert_row("njuskalo",page('<li class="listing"><h3><a href="/graficke-kartice/gpu-oglas-123">GPU</a></h3><p class="amount">1.100 €</p></li>'),"123","1100")

    def test_subito(self):
        self.assert_row("subito",page('<article><a href="/informatica/gpu-123.htm"></a><h3>GPU</h3><p class="index-module_price__abc">200 €</p></article>'),"123","200")

    def test_willhaben(self):
        path="kaufen-und-verkaufen/d/gpu-123/"
        attrs=[{"name":k,"values":[v]} for k,v in (("ADID","123"),("SEO_URL",path),("HEADING","GPU"),("PRICE","1000"),("PRICE_FOR_DISPLAY","€ 1.000"))]
        ad={"id":"123","description":"GPU","advertStatus":{"id":"active"},"attributes":{"attribute":attrs}}
        def doc():
            return page(script({"props":{"pageProps":{"searchResult":{"advertSummaryList":{"advertSummary":[ad]}}}}})+script({"@type":"ItemList","itemListElement":[{"url":"/iad/"+path}]},"application/ld+json","ld"))
        self.assert_row("willhaben",doc(),"123","1000")
        ad["id"]="456"
        self.assertFalse(r.extract(doc(),"willhaben")[0])

    def test_facebook(self):
        card='<a href="/marketplace/item/123/?ref=browse_tab"><span dir="auto">€1,200</span><span>GPU</span><span>City</span></a>'
        item=self.assert_row("facebook-marketplace",page(card),"123","1200")
        self.assertEqual(item["url"],"https://www.facebook.com/marketplace/item/123/")
        self.assertFalse(r.extract(page(card.replace("ref=browse_tab","unexpected=1")),"facebook-marketplace")[0])
        self.assert_row("facebook-marketplace",page(card.replace("€1,200","FREE")),"123",None)

    def test_reject_ambiguous_prices_and_nonlisting_pages(self):
        for raw in ("100 € / 200 €","€ 1.2","1.000 000 €","€100€","0 €","€ -5","100 € shipping"):
            self.assertIsNone(r.money(raw),raw)
        for source in r.ROUTES:
            with self.subTest(source=source):
                self.assertEqual(r.extract(page('<h1>Access denied</h1>'),source)[0],[])

if __name__=="__main__":
    unittest.main()
