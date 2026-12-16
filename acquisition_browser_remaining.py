"""Offline-only parsing of owner-saved auction, classifieds and forum pages.

Never fetch embedded cache URLs or follow tracking links. Auction bids, forum
title prices and ambiguous product-group prices are not fixed purchase asks.
"""
import json
import re
from decimal import Decimal
from urllib.parse import urljoin, urlsplit, urlunsplit, parse_qs
from acquisition_benelux import cls, text
from acquisition_text import redact_title
from acquisition_browser_heads import one
from eu_sources import profile

ROUTES = {
    "aukro-cz": ("https://aukro.cz/pc-komponenty", "CZK"),
    "aukro-sk": ("https://aukro.sk/komponenty-pre-pc", "EUR"),
    "aukcije-hr": ("https://aukcije.hr/komponente-za-pc", "EUR"),
    "osta-ee": ("https://www.osta.ee/kategooria/arvutid/komponendid", "EUR"),
    "sbazar": ("https://www.sbazar.cz/32-pocitace", "CZK"),
    "bazaraki": ("https://www.bazaraki.com/computers-and-games/hardware/", "EUR"),
    "insomnia": ("https://www.insomnia.gr/classifieds/category/1-hardware/", "EUR"),
    "jofogas": ("https://www.jofogas.hu/magyarorszag/asztali-pc-es-kiegeszitok", "HUF"),
    "hardware-fr": ("https://forum.hardware.fr/hfr/AchatsVentes/Hardware/liste_sujet-1.htm", "EUR"),
    "hardware-upgrade": ("https://www.hwupgrade.it/forum/forumdisplay.php?f=45", "EUR"),
    "htcmania": ("https://www.htcmania.com/forumdisplay.php?f=457", "EUR"),
    "ebay": ("https://www.ebay.de/b/Computer-Komponenten/175673/bn_1618755?_sop=10&rt=nc", "EUR"),
    "allegro": ("https://allegro.pl/kategoria/podzespoly-komputerowe-4226", "PLN"),
}
AUCTION = ("aukro-cz", "aukro-sk", "aukcije-hr")


def route(source):
    entry, currency = ROUTES[source]
    p = profile(source)
    if not p or entry not in [x["url"] for x in p["search_references"]]:
        raise ValueError("Offline route not in registry")
    return dict(source_id=source, entry=entry, host=urlsplit(entry).netloc, currency=currency)


def norm(s):
    if not isinstance(s, str):
        raise ValueError("Expected text")
    return " ".join(s.split())


def money(v):
    if isinstance(v, bool) or not isinstance(v, (int, float, str, Decimal)):
        raise ValueError("Expected amount")
    d = Decimal(str(v))
    if not d.is_finite() or d <= 0:
        raise ValueError("Invalid amount")
    return d


def native(href, r):
    u = urlsplit(urljoin(r["entry"], href or ""))
    s = r["source_id"]
    if u.scheme != "https" or u.netloc != r["host"] or u.fragment:
        raise ValueError("Non-native listing URL")
    q = parse_qs(u.query)
    query = ""
    if s in ("hardware-upgrade", "htcmania"):
        if u.path not in ("/forum/showthread.php", "/showthread.php") or set(q) != {"t"}:
            raise ValueError("Not a topic")
        ident = one(q["t"])
        if not re.fullmatch(r"\d+", ident):
            raise ValueError("Invalid topic identity")
        query = "t=" + ident
    elif s == "allegro":
        # Parse only a destination explicitly embedded in the saved document;
        # never request the tracking endpoint or manufacture an offer identity.
        if u.path == "/events/clicks":
            u = urlsplit(one(q.get("redirect", [])))
            if u.scheme != "https" or u.netloc != r["host"] or u.fragment:
                raise ValueError("Invalid embedded destination")
            m = re.fullmatch(r"/oferta/(\d+)", u.path)
            if not m:
                raise ValueError("Not an offer destination")
            ident = m[1]
        elif re.fullmatch(r"/produkt/[^/]+", u.path):
            ident = one(q.get("offerId", []))
            if not re.fullmatch(r"\d+", ident):
                raise ValueError("Invalid representative offer")
            query = "offerId=" + ident
        else:
            raise ValueError("Unsupported product destination")
    else:
        pattern = (r"/[^/]+-(\d+)" if s in AUCTION else {
            "osta-ee": r"/[^/]+-(\d+)\.html",
            "sbazar": r"/inzerat/(\d+)-[^/]+",
            "bazaraki": r"/adv/(\d+)_[^/]+/",
            "insomnia": r"/classifieds/item/(\d+)-[^/]+/",
            "jofogas": r"/[^/]+/[^/]+_(\d+)\.htm",
            "hardware-fr": r"/hfr/AchatsVentes/Hardware/[^/]+-sujet_(\d+)_1\.htm",
            "ebay": r"/itm/(\d+)",
        }[s])
        m = re.fullmatch(pattern, u.path)
        if not m:
            raise ValueError("Not a native listing")
        ident = m[1]
        if q:
            if s == "sbazar" and set(q) == {"lokalita"} and re.fullmatch(r"\d+", one(q["lokalita"])):
                pass
            elif s == "ebay" and set(q) <= {"itmmeta", "hash", "itmprp", "var", "_trkparms", "_trksid", "amdata"} and "var" not in q:
                pass
            else:
                raise ValueError("Unknown listing query")
    return urlunsplit((u.scheme, u.netloc, u.path, query, "")), ident


def amount(value, currency, prefix=False):
    unit = {"EUR": "€", "CZK": "Kč", "HUF": "Ft"}[currency]
    number = r"(\d+|\d{1,3}(?: \d{3})+)(?:[,.](\d{1,2}))?"
    if prefix:  # Bazaraki: explicit dot thousands, comma decimals.
        number = r"(\d+|\d{1,3}(?:\.\d{3})+)(?:,(\d{1,2}))?"
    m = re.fullmatch(re.escape(unit)+r"\s*"+number if prefix else number+r"\s*"+re.escape(unit), norm(value))
    if not m:
        return None
    d = Decimal(m[1].replace(" ", "").replace(".", "") + ("." + m[2] if m[2] else ""))
    return d if d > 1 else None


def row(url, ident, title, currency, price=None, kind="unknown", preview=False):
    title = redact_title(norm(title))
    if not title:
        raise ValueError("Empty title")
    return dict(url=url, listing_id=ident, title=title, price=str(price) if price is not None else None,
                currency=currency if price is not None else None, offer_kind=kind, preview=preview)


def aukro(dom, r):
    """Two independent embedded representations of the same captured category."""
    ld = json.loads(one(dom.xpath('//script[@id="jsonld-LISTING"]/text()')))
    if urlsplit(ld["url"]).path != urlsplit(r["entry"]).path or urlsplit(ld["url"]).netloc != r["host"]:
        raise ValueError("Category mismatch")
    state = json.loads(one(dom.xpath('//script[@id="ng-state"]/text()')))
    arrays = []
    for key, value in state["aukCache"].items():
        parts = key.split("\x1c")
        if len(parts) != 5 or parts[:2] != ["POST", "/backend-web/api/offers/searchItemsCommon"]:
            continue
        if json.loads(parts[3]).get("categorySeoUrl") == urlsplit(r["entry"]).path.strip("/"):
            arrays.append(value["b"]["content"])
    records = one(arrays)
    products = {}
    for p in ld["mainEntity"]["itemListElement"]:
        if p.get("@type") != "Product":
            continue
        _, ident = native(p["url"], r)
        if ident != str(p["sku"]) or ident in products:
            raise ValueError("Conflicting category SKU")
        products[ident] = p
    for a in records:
        try:
            ident = str(a["itemId"])
            p = products[ident]
            url, proof_id = native(p["url"], r)
            if ident != proof_id or not re.fullmatch(r"\d+", ident) or urlsplit(url).path != "/" + a["seoUrl"] + "-" + ident:
                raise ValueError("Offer URL mismatch")
            if norm(a["itemName"]) != norm(p["name"]) or a["itemState"] != "ACTIVE":
                raise ValueError("Inactive or title mismatch")
            price = None
            kind = ("auction_with_buy_now_unverified" if a["buyNowActive"] is True else "auction") if a["auction"] is True else "unknown"
            if a["buyNowActive"] is True and a["auction"] is False:
                kind = "fixed"
                b, current, offer = a["buyNowPrice"], a["price"], p["offers"]
                if b["currency"] == current["currency"] == offer["priceCurrency"] == r["currency"] and money(b["amount"]) == money(current["amount"]) == money(offer["price"]):
                    price = money(b["amount"])
            # Mixed auction/Buy Now withheld when the structured current offer
            # price represents the bid rather than the immediate purchase.
            yield row(url, ident, a["itemName"], r["currency"], price, kind)
        except (ValueError, KeyError, TypeError, ArithmeticError):
            yield None


def jofogas(dom, r):
    state = json.loads(one(dom.xpath('//script[@id="__NEXT_DATA__"]/text()')))
    records = state["props"]["pageProps"]["adList"]["ads"]
    visible = {}; conflicts = set()
    for a in dom.xpath('//a[.//h2 and contains(@href,".htm")]'):
        try:
            url, ident = native(a.get("href"), r)
            titles = {norm(text(n)) for n in a.xpath('.//h2')}
            if len(titles) != 1:
                conflicts.add(ident)
                continue
            value = (url, next(iter(titles)))
            if ident in visible and visible[ident] != value:
                conflicts.add(ident)
                continue
            visible[ident] = value
        except ValueError:
            continue
    for a in records:
        try:
            url, ident = native(a["url"], r)
            if ident in conflicts or str(a["list_id"]) != ident or visible.get(ident) != (url, norm(a["subject"])) or a["type"]["value"] != "s":
                raise ValueError("Not a corroborated sale card")
            p = a["price"]
            price = amount(p["label"], "HUF")
            if price is not None and price != money(p["value"]):
                price = None
            yield row(url, ident, a["subject"], "HUF", price, "fixed" if price is not None else "unknown")
        except (ValueError, KeyError, TypeError, ArithmeticError):
            yield None


def allegro(dom, r):
    scripts = [json.loads(n.text) for n in dom.xpath('//script[@type="application/json"]') if n.text and '"__listing_StoreState"' in n.text]
    records = one(scripts)["__listing_StoreState"]["items"]["elements"]
    headings = {}
    for a in dom.xpath('//h2/a[@href]'):
        headings.setdefault(a.get("href"), set()).add(norm(text(a)))
    for a in records:
        try:
            if a.get("type") != "product":
                yield None
                continue
            url, ident = native(a["url"], r)
            title = norm(a["title"]["text"])
            if a["offerId"] != ident or a["productDetails"]["representativeOfferId"] != ident or headings.get(a["url"]) != {title}:
                raise ValueError("Representative offer mismatch")
            # Product-group representative ask and purchase mode remain
            # ambiguous. Keep identity/title only pending authorized detail.
            yield row(url, ident, title, "PLN", kind="representative_offer")
        except (ValueError, KeyError, TypeError, ArithmeticError):
            yield None


def nodes(dom, s):
    if s == "osta-ee":
        return cls(dom, "offer-thumb")
    if s == "sbazar":
        return dom.xpath('//a[starts-with(@href,"/inzerat/")]')
    if s == "bazaraki":
        return dom.xpath('//a[starts-with(@href,"/adv/")]')
    if s == "insomnia":
        return cls(dom, "insAdvertsList")
    if s == "hardware-fr":
        return cls(dom, "sujet")
    if s in ("hardware-upgrade", "htcmania"):
        return dom.xpath('//a[starts-with(@id,"thread_title_")]')
    if s == "ebay":
        return [n for n in cls(dom, "su-item-card") if n.xpath('.//a[contains(@href,"/itm/")]')]
    raise ValueError("Unsupported source")


def visible(card, r):
    s, c = r["source_id"], r["currency"]
    price = None
    kind = "unknown"
    if s == "osta-ee":
        a = one(one(cls(card, "offer-thumb__title")).xpath('./a[@href]'))
        url, ident = native(a.get("href"), r)
        title = norm(" ".join(a.xpath('./text()')))
        if norm(card.get("data-bs-title")) != title or native(one(cls(card,"offer-thumb__link")).get("href"),r)[1] != ident:
            raise ValueError("Card title/image mismatch")
        if {n.get("data-id") for n in cls(card,"js-add-favorite")} != {ident}:
            raise ValueError("Card ID mismatch")
        if cls(card, "fa-gavel"):
            kind = "auction"
        else:
            kind = "fixed"
            price = amount(text(one(cls(card,"fs-3"))),c)
            if price is not None and price != money(card.get("data-price")):
                price = None
    elif s == "sbazar":
        a = card
        title = text(one(cls(card, "line-clamp-2")))
        p = cls(card, "text-neutral-black")
        price = amount(text(p[0]), c) if len(p) == 1 else None
        kind = "fixed" if price is not None else "unknown"
    elif s == "bazaraki":
        a = card
        title = text(one(card.xpath('.//p[contains(concat(" ",normalize-space(@class)," ")," line-clamp-3 ")]')))
        if set(card.xpath('.//meta[@itemprop="name"]/@content')) != {title}:
            raise ValueError("Card title mismatch")
        if card.xpath('.//meta[@itemprop="priceCurrency"]/@content') == [c]:
            raw = one(card.xpath('.//meta[@itemprop="price"]/@content'))
            p = cls(card, "text-xl")
            if len(p) == 1 and norm(text(p[0])) == norm(raw):
                price = amount(raw, c, prefix=True)
        kind = "fixed" if price is not None else "unknown"
    elif s == "insomnia":
        a = one(card.xpath('.//h4//a[@href]'))
        title = text(a)
        img = one(one(cls(card,"classified-product-thumb")).xpath('./a[@href]'))
        if native(img.get("href"),r)[1] != native(a.get("href"),r)[1]:
            raise ValueError("Card image mismatch")
        p = card.xpath('./p[contains(concat(" ",normalize-space(@class)," ")," cFilePrice ")]/span')
        price = amount(text(p[0]),c) if len(p)==1 else None
        kind = "fixed" if price is not None else "unknown"
    elif s == "hardware-fr":
        if "ligne_sticky" in card.get("class","").split():
            raise ValueError("Sticky topic")
        a = one(one(cls(card,"sujetCase3")).xpath('./a[@href]'))
        title = text(a)
        if not re.search(r"\[VDS\s*\]", title, re.I) or a.get("title") != "Sujet n°"+native(a.get("href"),r)[1]:
            raise ValueError("Not a sale topic")
        kind = "forum_sale_topic"
    elif s in ("hardware-upgrade","htcmania"):
        a = card
        title = text(a)
        if a.get("id") != "thread_title_"+native(a.get("href"),r)[1]:
            raise ValueError("Topic ID mismatch")
        if s=="hardware-upgrade" and "Importante:" in text(a.getparent()):
            raise ValueError("Sticky topic")
        if s=="htcmania" and norm(" ".join(a.getparent().xpath('./span[not(contains(@class,"smallfont"))]//text()'))) != "[ VENTA ACTIVA ]":
            raise ValueError("Not an active sale topic")
        kind = "forum_sale_topic"
    else:
        a = one(cls(card,"su-item-card__title"))
        title = text(one(a.xpath('.//h3')))
        media = one(cls(card,"su-card-container__media"))
        # Single-image link and carousel image links are both observed.
        links = [n for n in cls(media,"su-media-container__link")+cls(media,"image-treatment") if n.tag=="a"]
        if not links or {native(n.get("href"),r)[1] for n in links} != {native(a.get("href"),r)[1]}:
            raise ValueError("Card identity mismatch")
        # No explicit fixed-buying option was verified in this browse HTML.
        kind = "purchase_mode_unknown"
    url, ident = native(a.get("href"),r)
    return row(url, ident, title, c, price, kind)


def extract(body, r):
    from lxml import html
    dom = html.fromstring(body)
    s = r["source_id"]
    if s in AUCTION:
        candidates = aukro(dom, r)
    elif s == "jofogas":
        candidates = jofogas(dom, r)
    elif s == "allegro":
        candidates = allegro(dom, r)
    else:
        def generate():
            for n in nodes(dom,s):
                try:
                    yield visible(n,r)
                except (ValueError, KeyError, TypeError, AttributeError, ArithmeticError):
                    yield None
        candidates = generate()
    rows = {}; conflicts = set(); bad = duplicates = count = 0
    for a in candidates:
        count += 1
        if a is None:
            bad += 1
            continue
        ident = a["listing_id"]
        if ident in conflicts or ident in rows:
            duplicates += 1
            if ident in rows and rows[ident] != a:
                old = rows[ident]
                # Allegro sponsored direct and product-group cards can refer
                # to the same representative offer. Require all non-URL fields
                # to agree and prefer the actually observed direct offer path.
                if s=="allegro" and {k:v for k,v in old.items() if k!="url"}=={k:v for k,v in a.items() if k!="url"}:
                    if urlsplit(a["url"]).path=="/oferta/"+ident:
                        rows[ident]=a
                    continue
                del rows[ident]
                conflicts.add(ident)
            continue
        rows[ident] = a
    return list(rows.values()), dict(cards=count, parsed=len(rows), rejected=bad, duplicates=duplicates,
        conflicts=len(conflicts), priced=sum(a["price"] is not None for a in rows.values()),
        auction_only=sum(a["offer_kind"]=="auction" for a in rows.values()), offline_only=True)
