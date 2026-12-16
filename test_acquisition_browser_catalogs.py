import json
import unittest
import acquisition_browser_catalogs as a
import acquisition_dispatch as d

def parse(s,*parts):
    return a.extract("<html><body>"+"".join(parts)+"</body></html>",a.route(s))

def walla(i="123",img=None,price="150 €"):
    w=a.WALLA
    return f'<div class="{w}ckj4h"><a class="composition-item-card-image-module_link__ple0A" href="/item/gpu-{img or i}"></a><a class="{w}titleLink__cvSDT" href="/item/gpu-{i}"><h3 class="{w}title__GjAq9">RTX 3090</h3></a><span class="{w}currentPrice__mOTcZ">{price}</span></div>'

def vinted(i="123",ask="150,00 €",label="GPU, blagovna znamka: AMD, stanje: Dobro, 150.00 €, 158.00 €"):
    k="product-item-id-"+i
    return f'<div class="NoC3Da_new-item-box__container" data-testid="{k}"><a class="NoC3Da_new-item-box__overlay" data-testid="{k}--overlay-link" aria-labelledby="label{i}" href="/items/{i}-gpu?referrer=catalog"><span id="label{i}">{label}</span></a><img data-testid="{k}--image--img" alt="{label}"/><span data-testid="{k}--price-text">{ask}</span><span data-testid="total-combined-price">158,00 €</span></div>'

def article(s,price,loc="abc123",actual=None):
    path=f"/anzeigen/elektronik/computer/anzeige/gpu/{loc}.html" if s=="quoka" else f"/anunturi/electronice/anunt/gpu/{loc}.html?utm_source=chatgpt.com"
    return f'<div class="article-item" data-articleid="12345678-1234-1234-1234-123456789abc" location="{actual or loc}"><h2 class="article-title"><a href="{path}">GPU</a></h2><span class="article-price">{price}</span></div>'

class Catalogs(unittest.TestCase):
    def test_wallapop_all_locales_and_conflicts(self):
        for s in ("wallapop-es","wallapop-it","wallapop-pt"):
            rows,stats=parse(s,walla(),walla("124",img="999"),walla("125",price="1 €"))
            self.assertEqual((stats["parsed"],stats["priced"],stats["rejected"]),(2,1,1))
            self.assertEqual(rows[0]["price"],"150")
    def test_vinted_separate_ask_from_combined_fee(self):
        rows,stats=parse("vinted",vinted(),vinted("124",ask="158,00 €"))
        self.assertEqual(stats["priced"],1)
        self.assertEqual(rows[0]["price"],"150.00")
        self.assertIsNone(rows[1]["price"])
    def test_milanuncios_unbound_and_placeholder(self):
        good='<article data-testid="AD_CARD"><a class="ma-AdCardListingV2-TitleLink" href="/otros-componentes/gpu-123.htm">GPU</a><span class="ma-AdPrice-value">150 €</span></article>'
        bad=good.replace('href="/otros-componentes/gpu-123.htm"','')
        rows,stats=parse("milanuncios",good,bad,'<article class="ma-AdCardSkeletonGridStyle"></article>')
        self.assertEqual((stats["cards"],stats["parsed"],stats["rejected"]),(2,1,1))
    def test_quoka_and_publi24_native_currency(self):
        rows,stats=parse("quoka",article("quoka","150 EUR"),article("quoka","170 EUR","abc124",actual="wrong"))
        self.assertEqual(stats["parsed"],1)
        self.assertEqual(rows[0]["currency"],"EUR")
        rows,stats=parse("publi24",article("publi24",'<span class="new-price">150 RON</span><span class="old-price">200 RON</span>'))
        self.assertEqual(rows[0]["price"],"150")
        self.assertEqual(rows[0]["currency"],"RON")
    def test_okidoki(self):
        html='<div class="offer-card"><a class="offer-card__title-link" href="/item/gpu/123/">GPU</a><a class="offer-card__image-link" href="/item/gpu/123/"></a><span class="offer-card__price-value">1 200 €</span></div>'
        rows,stats=parse("okidoki",html)
        self.assertEqual(rows[0]["price"],"1200")
    def test_alio_closed(self):
        html='<a class="main_a_c_b" href="/skelbimai/gpu/ID123.html" data-ad-id="123" id="lv_ad_id_123"><div class="a-d_name_val">GPU</div><span class="main_price">150 €</span></a>'
        rows,stats=parse("alio",html,html.replace('class="main_a_c_b"','class="main_a_c_b is-closed"'))
        self.assertEqual((stats["parsed"],stats["rejected"]),(1,1))
    def test_annonce_native_czk(self):
        html='<div class="ext-item"><input name="articleId" value="123"><a class="clickable" href="/inzerat/gpu-123-abc.html">GPU</a><div class="request-type">Nabídka</div><strong class="mini-sticker"><span>1 500 Kč</span></strong></div>'
        rows,stats=parse("annonce",html)
        self.assertEqual((rows[0]["price"],rows[0]["currency"]),("1500","CZK"))
    def test_shpock_structured_visible_agreement(self):
        path="/de-at/i/Abc123/gpu"
        data={"@type":"ItemList","itemListElement":[{"url":"https://www.shpock.com"+path,"name":"GPU","offers":{"price":150,"priceCurrency":"eur"}}]}
        html=f'<script type="application/ld+json">{json.dumps(data)}</script><a href="{path}"><p class="StyledAssets__Title-sc-1ojzb7j-0">GPU</p><p class="StyledAssets__Title-sc-1ojzb7j-0 ItemCard__Price-sc-cy8zy7-0">€ 150</p></a>'
        rows,stats=parse("shpock",html)
        self.assertEqual(rows[0]["price"],"150")
        rows,stats=parse("shpock",html.replace("€ 150","€ 200"))
        self.assertEqual(stats["priced"],0)
    def test_all_offline_only(self):
        for s in a.ROUTES:
            with self.subTest(s=s),self.assertRaises(ValueError):d.prepare(s)
    def test_duplicate_conflicts_quarantined(self):
        rows,stats=parse("wallapop-es",walla(),walla(price="200 €"))
        self.assertEqual((stats["parsed"],stats["conflicts"]),(0,1))
