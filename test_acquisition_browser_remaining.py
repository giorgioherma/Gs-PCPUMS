import json
import unittest
import acquisition_browser_remaining as a
import acquisition_dispatch as d

def run(s,body):
    return a.extract("<html><body>"+body+"</body></html>",a.route(s))

def js(id,obj):
    return f'<script id="{id}" type="application/json">{json.dumps(obj)}</script>'

def auction(s,mode=True,mismatch=False):
    r=a.route(s);c=r["currency"];ident="123";url="https://"+r["host"]+"/gpu-"+ident
    p={"@type":"Product","sku":ident,"url":url,"name":"GPU","offers":{"price":150,"priceCurrency":c}}
    v={"itemId":123,"itemName":"GPU","seoUrl":"gpu","itemState":"ACTIVE","auction":not mode,"buyNowActive":mode,"price":{"amount":150,"currency":c},"buyNowPrice":{"amount":200 if mismatch else 150,"currency":c}}
    key="\x1c".join(["POST","/backend-web/api/offers/searchItemsCommon","page=0",json.dumps({"categorySeoUrl":r["entry"].split("/")[-1]}),"{}"])
    return js("jsonld-LISTING",{"url":r["entry"],"mainEntity":{"itemListElement":[p]}})+js("ng-state",{"aukCache":{key:{"b":{"content":[v]}}}})

class Remaining(unittest.TestCase):
    def test_auction_family_fixed_separate(self):
        for s in a.AUCTION:
            rows,stats=run(s,auction(s))
            self.assertEqual(rows[0]["price"],"150")
            self.assertEqual(rows[0]["currency"],a.route(s)["currency"])
            rows,stats=run(s,auction(s,False))
            self.assertEqual((stats["parsed"],stats["priced"],stats["auction_only"]),(1,0,1))
            self.assertEqual(run(s,auction(s,mismatch=True))[1]["priced"],0)
    def test_osta_bid_withheld(self):
        card='<figure class="offer-thumb" data-bs-title="GPU" data-price="150"><a class="offer-thumb__link" href="/gpu-123.html"></a><button class="js-add-favorite" data-id="123"></button><h3 class="offer-thumb__title"><a href="/gpu-123.html">GPU</a></h3><span class="fs-3">150€</span>{}</figure>'
        self.assertEqual(run("osta-ee",card.format(""))[1]["priced"],1)
        self.assertEqual(run("osta-ee",card.format('<i class="fa-gavel"></i>'))[1]["auction_only"],1)
        self.assertEqual(run("osta-ee",card.format("").replace('data-price="150"','data-price="200"'))[1]["priced"],0)
    def test_sbazar_only_native_classifieds(self):
        card='<a href="/inzerat/123-gpu?lokalita=123"><div class="line-clamp-2">GPU</div><b class="text-neutral-black">1 500 Kč</b></a>'
        rows,stats=run("sbazar",card+'<a href="/rozbalena-nabidka/fixture">shop</a>')
        self.assertEqual((stats["parsed"],rows[0]["price"]),(1,"1500"))
    def test_bazaraki_price_and_title_agreement(self):
        card='<a href="/adv/123_gpu/"><meta itemprop="name" content="GPU"><meta itemprop="price" content="€1.200,50"><meta itemprop="priceCurrency" content="EUR"><span class="text-xl">€1.200,50</span><p class="line-clamp-3">GPU</p></a>'
        self.assertEqual(run("bazaraki",card)[0][0]["price"],"1200.50")
        self.assertEqual(run("bazaraki",card.replace('content="€1.200,50"','content="€200"'))[1]["priced"],0)
    def test_insomnia(self):
        card='<li class="insAdvertsList"><p class="cFilePrice"><span>150 €</span></p><div class="classified-product-thumb"><a href="/classifieds/item/123-gpu/"></a></div><h4><span><a href="/classifieds/item/123-gpu/">GPU</a></span></h4></li>'
        self.assertEqual(run("insomnia",card)[0][0]["price"],"150")
        self.assertEqual(run("insomnia",card.replace('/123-gpu/','/124-gpu/',1))[1]["parsed"],0)
    def test_jofogas_structured_full_price(self):
        url="https://www.jofogas.hu/budapest/gpu_123.htm"
        v={"url":url,"list_id":123,"subject":"GPU","type":{"value":"s"},"price":{"label":"1 090 000 Ft","value":1090000}}
        state=lambda:js("__NEXT_DATA__",{"props":{"pageProps":{"adList":{"ads":[v]}}}})
        card=f'<a href="{url}"><h2>GPU</h2><h2>GPU</h2></a>'
        self.assertEqual(run("jofogas",state()+card)[0][0]["price"],"1090000")
        v["price"]["value"]=100
        self.assertEqual(run("jofogas",state()+card)[1]["priced"],0)
    def test_forum_topics_not_numeric_asks(self):
        card='<table><tr class="sujet"><td class="sujetCase3"><a title="Sujet n°123" href="/hfr/AchatsVentes/Hardware/gpu-sujet_123_1.htm">[VDS] GPU 150 €</a></td></tr></table>'
        self.assertEqual(run("hardware-fr",card)[1]["parsed"],1)
        self.assertEqual(run("hardware-fr",card)[1]["priced"],0)
        self.assertEqual(run("hardware-fr",card.replace("[VDS]","[ACH]"))[1]["parsed"],0)
        thread='<div><a id="thread_title_123" href="showthread.php?t=123">GPU</a></div>'
        self.assertEqual(run("hardware-upgrade",thread)[1]["parsed"],1)
        self.assertEqual(run("hardware-upgrade",thread.replace("<div>","<div>Importante: "))[1]["parsed"],0)
        active=thread.replace("<div>","<div><span>[ VENTA ACTIVA ]</span>")
        self.assertEqual(run("htcmania",active)[1]["parsed"],1)
        self.assertEqual(run("htcmania",active.replace("ACTIVA","CERRADA"))[1]["parsed"],0)
    def test_ebay_purchase_mode_unknown(self):
        card='<div class="su-item-card"><div class="su-card-container__media"><a class="su-media-container__link" href="https://www.ebay.de/itm/123?itmmeta=x"></a></div><a class="su-item-card__title" href="https://www.ebay.de/itm/123?itmmeta=x"><h3>GPU</h3></a><span class="su-item-card__price">EUR 150,00</span></div>'
        self.assertEqual(run("ebay",card)[1]["parsed"],1)
        self.assertEqual(run("ebay",card)[1]["priced"],0)
        multi=card.replace('<a class="su-media-container__link"','<a class="image-treatment"').replace('</a></div>','</a><a class="image-treatment" href="https://www.ebay.de/itm/123"></a></div>',1)
        self.assertEqual(run("ebay",multi)[1]["parsed"],1)
        self.assertEqual(run("ebay",multi.replace("/itm/123\"></a></div>","/itm/124\"></a></div>"))[1]["parsed"],0)
    def test_allegro_representative_identity(self):
        url="https://allegro.pl/produkt/gpu?offerId=123"
        v={"type":"product","url":url,"offerId":"123","title":{"text":"GPU"},"productDetails":{"representativeOfferId":"123"}}
        payload=js("state",{"__listing_StoreState":{"items":{"elements":[v]}}})
        card=f'<h2><a href="{url}">GPU</a></h2>'
        self.assertEqual(run("allegro",payload+card)[1]["parsed"],1)
        self.assertEqual(run("allegro",payload+card)[1]["priced"],0)
        self.assertEqual(run("allegro",payload+card.replace(">GPU<",">Other<"))[1]["parsed"],0)
    def test_offline_only(self):
        for source in a.ROUTES:
            with self.subTest(source=source),self.assertRaises(ValueError):d.prepare(source)

    def test_allegro_identical_direct_and_representative_alias(self):
        from urllib.parse import quote
        direct="https://allegro.pl/events/clicks?redirect="+quote("https://allegro.pl/oferta/123?bi_s=ads",safe="")
        product="https://allegro.pl/produkt/gpu?offerId=123"
        def item(url,title):
            return {"type":"product","url":url,"offerId":"123","title":{"text":title},"productDetails":{"representativeOfferId":"123"}}
        def body(title):
            return js("state",{"__listing_StoreState":{"items":{"elements":[item(product,"GPU"),item(direct,title)]}}})+f'<h2><a href="{product}">GPU</a></h2><h2><a href="{direct}">{title}</a></h2>'
        rows,stats=run("allegro",body("GPU"))
        self.assertEqual((stats["parsed"],stats["duplicates"],stats["conflicts"]),(1,1,0))
        self.assertEqual(rows[0]["url"],"https://allegro.pl/oferta/123")
        self.assertEqual(run("allegro",body("CPU"))[1]["conflicts"],1)
    def test_zero_placeholder_preserves_identity(self):
        card='<a href="/inzerat/123-gpu"><div class="line-clamp-2">GPU</div><b class="text-neutral-black">0 Kč</b></a>'
        self.assertEqual((run("sbazar",card)[1]["parsed"],run("sbazar",card)[1]["priced"]),(1,0))
    def test_mixed_auction_not_fixed_or_auction_only(self):
        body=auction("aukcije-hr").replace('"auction": false','"auction": true')
        rows,stats=run("aukcije-hr",body)
        self.assertEqual((stats["parsed"],stats["priced"],stats["auction_only"]),(1,0,0))
        self.assertEqual(rows[0]["offer_kind"],"auction_with_buy_now_unverified")
