"""Offline-only parsers for owner-supplied rendered marketplace catalog DOM.

No browser automation, network endpoints, recurring transport, or activation.
Luxmaart uses exact URL identity, not an inferred numeric native identifier.
Andele title hints come from the URL slug until an actual title is available.
"""
import re
from urllib.parse import urljoin, urlsplit
from acquisition_browser_remaining import row, amount
from acquisition_benelux import cls, text
from acquisition_browser_heads import one

ROUTES = {
    "luxmaart": "https://luxmaart.lu/en/recherche?category=electronique",
    "andele-mandele": "https://www.andelemandele.lv/perles/home/tehnika/#order:actual/attributes:413",
}

def native(href, source):
    u = urlsplit(urljoin(ROUTES[source], href or ""))
    if u.scheme != "https" or u.netloc != urlsplit(ROUTES[source]).netloc or u.query or u.fragment:
        raise ValueError("Non-native listing URL")
    pattern = (r"/annonce/[a-z0-9-]+-\d{13}" if source == "luxmaart"
               else r"/perle/(\d+)/([a-z0-9.-]+)/")
    m = re.fullmatch(pattern, u.path)
    if not m:
        raise ValueError("Unbound listing path")
    return u.geturl(), m

def euro(raw):
    raw = " ".join(raw.split())
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?\s*€", raw):
        raw = raw.replace(".", "")
    return amount(raw, "EUR")

def extract(body, source):
    from lxml import html
    dom = html.fromstring(body)
    if source == "luxmaart":
        cards = dom.xpath('//article[@data-testid="listing-card"][ancestor::*[contains(concat(" ",normalize-space(@class)," ")," estate-grid ")]]')
    elif source == "andele-mandele":
        cards = dom.xpath('//*[@data-role="catalog.results"]//*[@data-role="product-card"][not(ancestor::*[@data-bind="products.slideshow"])]')
    else:
        raise ValueError("Unsupported rendered catalog")
    rows = {}
    conflicts = set()
    rejected = inactive = 0
    for card in cards:
        try:
            if source == "luxmaart":
                a = one(card.xpath('.//h2/a[@href]'))
                url, _ = native(a.get("href"), source)
                if {native(n.get("href"), source)[0] for n in card.xpath('.//h2/a[@href]')} != {url}:
                    raise ValueError("Ambiguous title")
                title = text(a)
                ident = None
                key = url
                prices = [n for n in cls(card,"font-bold") if n.tag=="span" and "text-base" in n.get("class","").split()]
                basis = "visible_title"
            else:
                a = one(cls(card,"product-card__link"))
                url, m = native(a.get("href"), source)
                ident, slug = m.groups()
                if card.get("data-id") != ident or set(card.xpath('.//*[@data-bind="favorites.toggle"]/@data-id')) - {ident}:
                    raise ValueError("Card identity mismatch")
                if "inactive" in card.get("class","").split():
                    inactive += 1
                    continue
                title = " ".join(slug.replace("-"," ").split())
                key = ident
                prices = cls(card,"product-card__price")
                basis = "url_slug_hint"
            price = None
            if len(prices)==1 and not prices[0].xpath('.//del|.//s|.//strike'):
                price = euro(text(prices[0]))
            record = row(url, ident, title, "EUR", price, "ask" if price is not None else "unknown")
            record["title_basis"] = basis
            record["identity_mode"] = "url_only" if ident is None else "native_card"
            if key in rows and rows[key] != record:
                conflicts.add(key)
            rows[key] = record
        except (ValueError,TypeError,AttributeError,ArithmeticError):
            rejected += 1
    for key in conflicts:
        rows.pop(key,None)
    return list(rows.values()), dict(cards=len(cards), parsed=len(rows), rejected=rejected,
        inactive=inactive, conflicts=len(conflicts), priced=sum(r["price"] is not None for r in rows.values()),
        offline_only=True)
