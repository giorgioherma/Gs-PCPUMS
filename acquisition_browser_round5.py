"""Offline readers for the owner-supplied Round 5 and Facebook HTML.

No retrieval, private endpoint replay, scope inference or source activation.
Use only native listing cards or corroborated category data already in HTML.
"""
import json
import re
from decimal import Decimal
from urllib.parse import urljoin, urlsplit, urlunsplit

from lxml import html
from acquisition_browser_remaining import row, norm

ROUTES = {
    "tweakers": "https://tweakers.net/componenten-en-randapparatuur/aanbod/",
    "skelbiu": "https://www.skelbiu.lt/skelbimai/",
    "adverts-ie": "https://www.adverts.ie/for-sale/computers/desktops-and-monitors/125/",
    "car-gr": "https://www.car.gr/xyma/7363/diafora-ypologistwn-aksesoyar.html",
    "hardverapro": "https://hardverapro.hu/aprok/pc_szerver/asztali_gep/index.html",
    "index-oglasi": "https://www.index.hr/oglasi/informatika/pc-racunala",
    "kleinanzeigen": "https://www.kleinanzeigen.de/s-pc-zubehoer-software/sortierung:neuste/c225",
    "leboncoin": "https://www.leboncoin.fr/recherche?category=15",
    "markt-de": "https://www.markt.de/elektronik-technik/computer/pcs-hardware/",
    "njuskalo": "https://www.njuskalo.hr/pc-komponente",
    "subito": "https://www.subito.it/annunci-italia/vendita/informatica/",
    "willhaben": "https://www.willhaben.at/iad/kaufen-und-verkaufen/marktplatz/pc-komponenten-5878",
    "facebook-marketplace": "https://www.facebook.com/marketplace/",
}

PATTERNS = {
    "tweakers": r"/aanbod/(\d+)/[^/]+\.html",
    "skelbiu": r"/skelbimai/[^/]+-(\d+)\.html",
    "adverts-ie": r"/(?:desktops|monitors|memory|graphics-cards|motherboards|processors)/[^/]+/(\d+)/?",
    "car-gr": r"/xyma/view/(\d+)-[^/]+",
    "hardverapro": r"/apro/([^/]+)/friss\.html",
    "index-oglasi": r"/oglasi/informatika/[^/]+/oglas/[^/]+/(\d+)/?",
    "kleinanzeigen": r"/s-anzeige/[^/]+/(\d+)-\d+-\d+",
    "leboncoin": r"/ad/ordinateurs/(\d+)",
    "markt-de": r"/[^/]+/a/([a-f0-9]{8})/",
    "njuskalo": r"/[^/]+/[^/]+-oglas-(\d+)",
    "subito": r"/informatica/[^/]+-(\d+)\.htm",
    "willhaben": r"/iad/kaufen-und-verkaufen/d/[^/]+-(\d+)/",
    "facebook-marketplace": r"/marketplace/item/(\d+)/?",
}

# Only remove observed non-identity tracking/region hints from native links.
QUERY_KEYS = {
    "markt-de": {"geoUrlId"},
    "facebook-marketplace": {"ref", "referral_code", "referral_story_type", "__tn__", "tracking", "mibextid"},
}


def native(source, href):
    if not isinstance(href, str) or not href:
        raise ValueError("Missing native URL")
    u = urlsplit(urljoin(ROUTES[source], href))
    if u.scheme != "https" or u.netloc != urlsplit(ROUTES[source]).netloc or u.fragment:
        raise ValueError("Foreign or malformed URL")
    from urllib.parse import parse_qsl
    if set(k for k, _ in parse_qsl(u.query, keep_blank_values=True)) - QUERY_KEYS.get(source, set()):
        raise ValueError("Unrecognized URL parameters")
    m = re.fullmatch(PATTERNS[source], u.path)
    if not m:
        raise ValueError("Not a native listing")
    path = "/marketplace/item/" + m[1] + "/" if source == "facebook-marketplace" else u.path
    return urlunsplit((u.scheme, u.netloc, path, "", "")), m[1]


def one(items):
    if len(items) != 1:
        raise ValueError("Expected one field")
    return items[0]


def txt(node):
    return norm(node.text_content())


def with_class(node, name):
    return node.xpath('.//*[contains(concat(" ",normalize-space(@class)," ")," '+name+' ")]')


def money(value, currency="EUR", style="eu"):
    """Full-string grammar only, never pick a number from surrounding copy."""
    if not isinstance(value, str):
        return None
    s = norm(value)
    if currency == "HUF":
        m = re.fullmatch(r"(\d+|\d{1,3}(?: \d{3})+)\s*Ft", s)
        raw = m[1].replace(" ", "") if m else None
    elif style == "en":
        m = re.fullmatch(r"€\s*(\d+|\d{1,3}(?:,\d{3})+)(\.\d{1,2})?", s)
        raw = m[1].replace(",", "")+(m[2] or "") if m else None
    else:
        s = re.sub(r"\s*VB$", "", s)
        m = re.fullmatch(r"(?:€\s*)?(\d+|\d{1,3}(?:\.\d{3})+|\d{1,3}(?: \d{3})+)(,\d{1,2})?\s*(€)?", s)
        raw = m[1].replace(".", "").replace(" ", "")+(m[2] or "").replace(",", ".") if m and (s.startswith("€") != bool(m[3])) else None
    if raw is None:
        return None
    d = Decimal(raw)
    return d if d.is_finite() and d > 0 else None


def price_nodes(nodes, currency="EUR", style="eu"):
    if not nodes or any(n.xpath('.//del|.//s|.//strike') for n in nodes):
        return None
    values = {money(txt(n), currency, style) for n in nodes}
    return values.pop() if len(values) == 1 else None


def next_data(dom):
    return json.loads(one(dom.xpath('//script[@id="__NEXT_DATA__"]')).text)


def structured_leboncoin(dom):
    cards = dom.xpath('//article[@aria-label][.//a[contains(@href,"/ad/ordinateurs/")]]')
    try:
        ads = next_data(dom)["props"]["pageProps"]["searchData"]["ads"]
    except (ValueError, KeyError, TypeError):
        return cards, {}
    bound = {}
    for ad in ads:
        if isinstance(ad, dict):
            key = str(ad.get("list_id"))
            if key in bound:
                bound[key] = None
            else:
                bound[key] = ad
    return cards, bound


def structured_willhaben(dom):
    data = next_data(dom)["props"]["pageProps"]["searchResult"]["advertSummaryList"]["advertSummary"]
    urls = set()
    for script in dom.xpath('//script[@type="application/ld+json"]'):
        try:
            v = json.loads(script.text)
            if isinstance(v, dict) and v.get("@type") == "ItemList":
                for item in v["itemListElement"]:
                    urls.add(native("willhaben", item["url"])[0])
        except (ValueError, KeyError, TypeError):
            continue
    visible = {}
    for a in dom.xpath('//a[starts-with(@id,"search-result-entry-header-")]'):
        try:
            u, ident = native("willhaben", a.get("href"))
            if a.get("id") != "search-result-entry-header-"+ident:
                continue
            visible[ident] = (u, txt(one(a.xpath('.//h3'))), price_nodes(a.xpath('.//*[@data-testid="search-result-entry-price-'+ident+'"]')))
        except ValueError:
            continue
    return data, (urls, visible)


def card_record(source, card, context):
    def link(q):
        return one(card.xpath(q))
    currency = "HUF" if source == "hardverapro" else "EUR"
    ident_override = None
    if source == "tweakers":
        a = one(card.xpath('.//p[contains(concat(" ",normalize-space(@class)," ")," title ")]/a'))
        title = txt(a)
        prices = card.xpath('.//td[@class="vaprice"]//a')
        if any(native(source,n.get("href")) != native(source,a.get("href")) for n in prices):
            raise ValueError("Price link mismatch")
        price = money(re.sub(r",-$","",txt(prices[0]))) if len(prices)==1 else None
    elif source == "skelbiu":
        a = card
        ident = native(source,a.get("href"))[1]
        if card.get("data-item-id") != ident or card.get("id") != "ads"+ident:
            raise ValueError("Card identity mismatch")
        title = one(list({txt(n) for n in with_class(card,"title")}))
        price = price_nodes(with_class(card,"price"))
    elif source == "adverts-ie":
        a = link('.//div[@class="title"]/a')
        title = txt(a)
        prices = card.xpath('.//div[@class="price"]/a')
        if any(native(source,n.get("href")) != native(source,a.get("href")) for n in prices):
            raise ValueError("Price link mismatch")
        if card.xpath('.//button[@data-ad-id]/@data-ad-id') != [native(source,a.get("href"))[1]]:
            raise ValueError("Card identity mismatch")
        price = price_nodes(prices, style="en")
    elif source == "car-gr":
        a = card
        title = txt(link('.//h3'))
        price = price_nodes([n for n in with_class(card,"text-xl") if "font-bold" in n.get("class","").split()])
    elif source == "hardverapro":
        a = link('.//h1/a[contains(@href,"/apro/")]')
        title = txt(a)
        ident_override = card.get("data-uadid")
        if not re.fullmatch(r"\d+", ident_override or "") or any(native(source,n.get("href")) != native(source,a.get("href")) for n in with_class(card,"uad-image")):
            raise ValueError("Unbound card ID")
        # Reserved offers are not active asks; retain identity with unknown ask.
        price = price_nodes(with_class(card,"uad-price"), currency)
        if "uad-status-iced" in card.get("class","").split():
            price = None
    elif source == "index-oglasi":
        a = card
        title = txt(link('.//h3'))
        if norm(a.get("title","")) != title:
            raise ValueError("Title mismatch")
        price = price_nodes([n for n in with_class(card,"text-brand") if "font-bold" in n.get("class","").split() and n.tag=="span"])
    elif source == "kleinanzeigen":
        a = link('.//h3/a')
        title = txt(a)
        if card.get("data-adid") != native(source,a.get("href"))[1] or native(source,card.get("data-href")) != native(source,a.get("href")):
            raise ValueError("Card identity mismatch")
        price = price_nodes([n for n in with_class(card,"text-title3") if n.tag=="p"])
    elif source == "leboncoin":
        a = link('.//a[contains(@href,"/ad/ordinateurs/")]')
        title = norm(card.get("aria-label",""))
        u, ident = native(source,a.get("href"))
        ad = context.get(ident)
        if not ad or ad.get("status") != "active" or ad.get("ad_type") != "offer" or native(source,ad.get("url")) != (u, ident) or norm(ad.get("subject","")) != title:
            raise ValueError("Uncorroborated active offer")
        price = None
        values = ad.get("price")
        cents = ad.get("price_cents")
        if isinstance(values,list) and len(values)==1 and type(values[0]) in (int,float) and type(cents) is int:
            p = Decimal(str(values[0]))
            if p.is_finite() and p > 0 and p*100 == cents:
                price = p
    elif source == "markt-de":
        a = link('.//h2/a')
        title = txt(a)
        if card.get("id") != "markt_result_"+native(source,a.get("href"))[1]:
            raise ValueError("Card ID mismatch")
        price = price_nodes(with_class(card,"clsy-c-result-list-item__price-amount"))
        if [txt(n) for n in with_class(card,"clsy-c-result-list-item__price-label")] not in (["Festpreis"],["VB"]):
            price = None
    elif source == "njuskalo":
        a = link('.//h3/a')
        title = txt(a)
        price = price_nodes(card.xpath('.//p[contains(concat(" ",normalize-space(@class)," ")," amount ")]'))
    elif source == "subito":
        a = link('.//a[contains(@href,"/informatica/")]')
        title = txt(link('.//h3'))
        price = price_nodes(card.xpath('.//p[contains(@class,"index-module_price")]'))
    elif source == "willhaben":
        urls, visible = context
        attrs = {}
        for attr in card["attributes"]["attribute"]:
            name = attr["name"]
            if name in attrs:
                raise ValueError("Duplicate attribute")
            attrs[name] = attr["values"]
        ident = str(card["id"])
        title = norm(card["description"])
        u, token = native(source,"/iad/"+one(attrs["SEO_URL"]))
        if (ident != token or attrs["ADID"] != [ident] or attrs["HEADING"] != [card["description"]]
                or u not in urls or card["advertStatus"]["id"] != "active"):
            raise ValueError("Uncorroborated active listing")
        price = money(one(attrs.get("PRICE_FOR_DISPLAY", [""])))
        raw = one(attrs.get("PRICE", [""]))
        if not re.fullmatch(r"\d+(?:\.\d{1,2})?", raw) or price != Decimal(raw):
            price = None
        if ident in visible:
            vu, vt, vp = visible[ident]
            if (vu, vt) != (u,title):
                raise ValueError("Visible identity/title mismatch")
            if vp != price:
                price = None
        return row(u,ident,title,currency,price,"ask" if price is not None else "unknown")
    else: # Facebook general DOM card: exact observed leaf layout, never infer scope.
        a = card
        spans = [n for n in card.xpath('.//span[not(.//span)]') if txt(n)]
        if len(spans)!=3 or spans[0].get("dir")!="auto" or any(n.get("dir") for n in spans[1:]):
            raise ValueError("Unexpected marketplace card layout")
        title = txt(spans[1])
        raw_price = txt(spans[0])
        price = money(raw_price,style="en")
        if price is None and not raw_price.startswith("€"):
            # Support evidenced Czech currency only when amount is explicit.
            match = re.fullmatch(r"(?:CZK\s*(\d+|\d{1,3}(?:,\d{3})+)|(\d+|\d{1,3}(?: \d{3})+)\s*(?:CZK|Kč))",raw_price)
            if match:
                currency = "CZK"
                price = Decimal((match[1] or match[2]).replace(",","").replace(" ",""))
                if price <= 0:
                    price = None
        return row(*native(source,a.get("href")),title,currency,price,"ask" if price is not None else "unknown")
    url, ident = native(source,a.get("href"))
    return row(url,ident_override or ident,title,currency,price,"ask" if price is not None else "unknown")


SELECTORS = {
    "tweakers": '//tr[.//p[contains(concat(" ",normalize-space(@class)," ")," title ")]/a[contains(@href,"/aanbod/")]][.//td[@class="vaprice"]]',
    "skelbiu": '//a[@data-item-id][contains(concat(" ",normalize-space(@class)," ")," standard-list-item ")]',
    "adverts-ie": '//div[contains(concat(" ",normalize-space(@class)," ")," sr-grid-cell ")]',
    "car-gr": '//a[contains(@href,"/xyma/view/") and .//h3]',
    "hardverapro": '//li[@data-uadid][.//h1/a[contains(@href,"/apro/")]]',
    "index-oglasi": '//a[@data-ad-id][contains(@href,"/oglas/")][.//h3]',
    "kleinanzeigen": '//ul[@id="srchrslt-adtable"]//article[@data-adid][.//h3/a]',
    "markt-de": '//li[starts-with(@id,"markt_result_")][.//h2/a]',
    "njuskalo": '//li[contains(concat(" ",normalize-space(@class)," ")," listing ")][.//h3/a]',
    "subito": '//article[.//a[contains(@href,"/informatica/")]][.//h3]',
    "facebook-marketplace": '//a[contains(@href,"/marketplace/item/")][.//span]',
}


def extract(body, source):
    if source not in ROUTES:
        raise ValueError("Unsupported source")
    dom = html.fromstring(body)
    context = None
    if source == "leboncoin":
        cards, context = structured_leboncoin(dom)
    elif source == "willhaben":
        try:
            cards, context = structured_willhaben(dom)
        except (ValueError, KeyError, TypeError, AttributeError):
            cards = []
    else:
        cards = dom.xpath(SELECTORS[source])
    rows, conflicts, known_prices, url_keys = {}, set(), {}, {}
    rejected = 0
    for card in cards:
        try:
            record = card_record(source,card,context)
            key = record["listing_id"]
            if record["price"] is not None:
                value = (Decimal(record["price"]), record["currency"])
                if key in known_prices and known_prices[key] != value:
                    conflicts.add(key)
                known_prices[key] = value
            url = record["url"]
            if url in url_keys and url_keys[url] != key:
                conflicts.update((key,url_keys[url]))
            url_keys[url] = key
            if key in rows and rows[key] != record:
                previous = rows[key]
                stable = ("url", "listing_id", "title")
                same_identity = all(previous[k] == record[k] for k in stable)
                if same_identity and (previous["price"] is None or record["price"] is None):
                    record = dict(record, price=None, currency=None, offer_kind="unknown")
                elif (not same_identity or previous["currency"] != record["currency"]
                        or Decimal(previous["price"]) != Decimal(record["price"])):
                    conflicts.add(key)
            rows[key] = record
        except (ValueError,KeyError,TypeError,AttributeError,ArithmeticError):
            rejected += 1
    for key in conflicts:
        rows.pop(key,None)
    return list(rows.values()), dict(cards=len(cards),parsed=len(rows),rejected=rejected,
        conflicts=len(conflicts),priced=sum(r["price"] is not None for r in rows.values()),offline_only=True)
