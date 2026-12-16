"""Offline-only browser-sample parsers. Never used as live transport plans.
Used to qualify card mappings for possible future authorized interfaces.
"""
import re
import json
from decimal import Decimal
from urllib.parse import urljoin, urlsplit, urlunsplit
from acquisition_benelux import cls, text
from acquisition_browser_heads import one
from acquisition_text import redact_title
from eu_sources import profile

ROUTES = {
    "wallapop-es": ("https://es.wallapop.com/electronica", "EUR"),
    "wallapop-it": ("https://it.wallapop.com/informatica-e-elettronica/componenti-pc", "EUR"),
    "wallapop-pt": ("https://pt.wallapop.com/informatica-e-eletronicos", "EUR"),
    "vinted": ("https://www.vinted.si/catalog/3581-namizni-racunalniki/brand/536855-amd", "EUR"),
    "milanuncios": ("https://www.milanuncios.com/informatica-segunda-mano/componentes-pc.htm", "EUR"),
    "quoka": ("https://www.quoka.de/anzeigen/elektronik/computer/", "EUR"),
    "publi24": ("https://www.publi24.ro/anunturi/electronice/calculatoare/componente/", "RON"),
    "okidoki": ("https://www.okidoki.ee/buy/2502/", "EUR"),
    "alio": ("https://www.alio.lt/kompiuterija/kompiuteriu-dalys/parduoda.html", "EUR"),
    "annonce": ("https://www.annonce.cz/hardware.html", "CZK"),
    "shpock": ("https://www.shpock.com/de-at/c/electronics_computers-pc-laptops_computer-components-parts/s/Gaming-Pc", "EUR"),
}
WALLA = "retrieval-item-card-module_RetrievalItemCard__"


def route(source):
    entry, currency = ROUTES[source]
    p = profile(source)
    if not p or entry not in [x["url"] for x in p["search_references"]]:
        raise ValueError("Offline route not in source registry")
    return dict(source_id=source, entry=entry, host=urlsplit(entry).netloc, currency=currency)


def native(href, r):
    u = urlsplit(urljoin(r["entry"], href or ""))
    if u.scheme != "https" or u.netloc != r["host"]:
        raise ValueError("Non-native link")
    s = r["source_id"]
    if s.startswith("wallapop-"):
        pattern = r"/item/[^/]+-(\d+)/?"
    else:
        pattern = {"vinted": r"/items/(\d+)-[^/]+/?", "milanuncios": r"/[^/]+/[^/]+-(\d+)\.htm", "quoka": r"/anzeigen/.+/anzeige/[^/]+/([a-z0-9]+)\.html", "publi24": r"/anunturi/.+/anunt/[^/]+/([a-z0-9]+)\.html", "okidoki": r"/item/[^/]+/(\d+)/?", "alio": r"/skelbimai/[^/]+/ID(\d+)\.html", "annonce": r"/inzerat/[^/]+-(\d+)-[a-z0-9]+\.html", "shpock": r"/de-at/i/([A-Za-z0-9_-]+)/[^/]+/?"}[s]
    m = re.fullmatch(pattern, u.path)
    # Only observed catalog/tracking queries may be discarded.
    if not m or (u.query and not (s == "vinted" and u.query == "referrer=catalog" or s == "publi24" and u.query == "utm_source=chatgpt.com")):
        raise ValueError("Unverified native path or query")
    return urlunsplit((u.scheme, u.netloc, u.path, "", "")), m[1]


def amount(value, currency, prefix=False):
    value = " ".join(value.split())
    unit = {"EUR": r"(?:€|EUR)", "CZK": r"Kč", "RON": r"RON"}[currency]
    number = r"(\d+|\d{1,3}(?: \d{3})+)(?:[,.](\d{1,2}))?"
    m = re.fullmatch(unit+r"\s*"+number if prefix else number+r"\s*"+unit,value)
    if not m:
        return None
    d = Decimal(m[1].replace(" ", "") + ("." + m[2] if m[2] else ""))
    return d if d > 1 else None


def cards(dom, s):
    if s.startswith("wallapop-"):
        return cls(dom, WALLA+"ckj4h")
    if s == "vinted":
        return cls(dom, "NoC3Da_new-item-box__container")
    if s == "milanuncios":
        return dom.xpath('//article[@data-testid="AD_CARD"]')
    if s == "shpock":
        return dom.xpath('//a[starts-with(@href,"/de-at/i/")]')
    return cls(dom, {"quoka":"article-item", "publi24":"article-item", "okidoki":"offer-card", "alio":"main_a_c_b", "annonce":"ext-item"}[s])


def fields(card, r, structured):
    s = r["source_id"]
    c = r["currency"]
    prefix = False
    if s.startswith("wallapop-"):
        a = one(cls(card, WALLA+"titleLink__cvSDT"))
        title = text(one(cls(a,WALLA+"title__GjAq9")))
        p = cls(card,WALLA+"currentPrice__mOTcZ")
        images = cls(card,"composition-item-card-image-module_carousel__link__MVpAi") + cls(card,"composition-item-card-image-module_link__ple0A")
        if native(one(images).get("href"),r)[1] != native(a.get("href"),r)[1]:
            raise ValueError("Conflicting image identity")
    elif s == "vinted":
        a = one(cls(card,"NoC3Da_new-item-box__overlay"))
        _, ident = native(a.get("href"),r)
        key = "product-item-id-"+ident
        if card.get("data-testid") != key or a.get("data-testid") != key+"--overlay-link":
            raise ValueError("Product ID mismatch")
        alt = one(card.xpath('.//img[@data-testid=$k]/@alt',k=key+"--image--img"))
        label = text(one(card.xpath('.//*[@id=$k]',k=a.get("aria-labelledby",""))))
        if label != " ".join(alt.split()) or ", blagovna znamka:" not in label:
            raise ValueError("Title label mismatch")
        title = label.split(", blagovna znamka:",1)[0]
        p = card.xpath('.//*[@data-testid=$k]',k=key+"--price-text")
        # The separate combined price includes buyer protection; do not use it as the ask.
    elif s == "milanuncios":
        a = one(cls(card,"ma-AdCardListingV2-TitleLink"))
        title = text(a)
        p = cls(card,"ma-AdPrice-value")
    elif s in ("quoka","publi24"):
        a = one(one(cls(card,"article-title")).xpath('./a[@href]'))
        title = text(a)
        if card.get("location") != native(a.get("href"),r)[1] or not re.fullmatch(r"[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}",card.get("data-articleid","")):
            raise ValueError("Card identity mismatch")
        p = cls(card,"article-price")
        if len(p)==1 and (cls(p[0],"new-price") or cls(p[0],"old-price")):
            p = cls(p[0],"new-price")
    elif s == "okidoki":
        a = one(cls(card,"offer-card__title-link"))
        title = text(a)
        if native(one(cls(card,"offer-card__image-link")).get("href"),r)[1] != native(a.get("href"),r)[1]:
            raise ValueError("Image identity mismatch")
        p = cls(card,"offer-card__price-value")
    elif s == "alio":
        a = card
        _, ident = native(a.get("href"),r)
        if a.get("data-ad-id") != ident or a.get("id") != "lv_ad_id_"+ident or "is-closed" in a.get("class","").split():
            raise ValueError("Closed or conflicting card")
        title = text(one(cls(card,"a-d_name_val")))
        p = cls(card,"main_price")
    elif s == "annonce":
        if text(one(cls(card,"request-type"))) != "Nabídka":
            raise ValueError("Not an offer")
        a = one(cls(card,"clickable"))
        if one(card.xpath('.//input[@name="articleId"]/@value')) != native(a.get("href"),r)[1]:
            raise ValueError("Card identity mismatch")
        title = text(a)
        p = cls(card,"mini-sticker")
    else:
        a = card
        _, ident = native(a.get("href"),r)
        item = structured[ident]
        title = text(one([n for n in cls(a,"StyledAssets__Title-sc-1ojzb7j-0") if "ItemCard__Price-sc-cy8zy7-0" not in n.get("class","").split()]))
        if title != item["name"] or item["offers"]["priceCurrency"].upper() != "EUR":
            raise ValueError("Structured title/currency mismatch")
        p = cls(a,"ItemCard__Price-sc-cy8zy7-0")
        prefix = True
    url,ident = native(a.get("href"),r)
    price = amount(text(p[0]),c,prefix) if len(p)==1 else None
    if s == "shpock" and price is not None and price != Decimal(str(item["offers"]["price"])):
        price = None
    if s == "vinted" and price is not None:
        alt_prices = re.findall(r"(\d+(?:\.\d{2})?)\s*€",label)
        if len(alt_prices)<2 or price != Decimal(alt_prices[-2]):
            price = None
    return url,ident,redact_title(title),price


def extract(body,r):
    from lxml import html
    dom = html.fromstring(body)
    s = r["source_id"]
    structured = {}
    if s == "shpock":
        docs = [json.loads(n.text) for n in dom.xpath('//script[@type="application/ld+json"]')]
        items = one([d["itemListElement"] for d in docs if isinstance(d,dict) and d.get("@type")=="ItemList"])
        for item in items:
            _,ident = native(item["url"],r)
            if ident in structured:
                raise ValueError("Duplicate structured identity")
            structured[ident]=item
    nodes = cards(dom,s)
    rows = {}; conflicts = set(); bad=0; duplicates=0
    for card in nodes:
        try:
            url,ident,title,price=fields(card,r,structured)
            if not title:
                raise ValueError("Empty title")
            # Diagnostic records are transient, not market observations or index writes.
            row=dict(url=url,listing_id=ident,title=title,price=str(price) if price is not None else None,currency=r["currency"] if price is not None else None)
            if ident in conflicts or ident in rows:
                duplicates+=1
                if ident in rows and rows[ident]!=row:
                    del rows[ident]; conflicts.add(ident)
                continue
            rows[ident]=row
        except (ValueError,TypeError,AttributeError,ArithmeticError,KeyError):
            bad+=1
    return list(rows.values()),dict(cards=len(nodes),parsed=len(rows),rejected=bad,duplicates=duplicates,conflicts=len(conflicts),priced=sum(x["price"] is not None for x in rows.values()),offline_only=True)
