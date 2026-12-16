"""Browser-evidenced card parsers; no network or activation.
Only LOCAL_CANDIDATES may enter the existing diagnostic dispatcher.
Other sources are available for offline structural tests only.
"""
import re
from decimal import Decimal
from urllib.parse import urljoin, urlsplit, urlunsplit, parse_qs
from acquisition_benelux import cls, text
from acquisition_text import redact_title
from eu_sources import profile

ROUTES = {
    "hardwarehalle": ("https://hardwarehalle.com/en/inserate", "misc-components"),
    "soov": ("https://soov.ee/227-lauaarvutid/order-date_added/listings.html", "desktop"),
    "bazar-lu": ("https://www.bazar.lu/Scripts/sql.exe?Sql=Search.phs&SqlDB=bazar&category=31", "misc-components"),
    "maltapark": ("https://maltapark.com/listings/category/13/", "misc-components"),
    "hinnavaatlus": ("https://foorum.hinnavaatlus.ee/viewforum.php?f=3", "misc-components"),
}
LOCAL_CANDIDATES = ("hardwarehalle",)


def route(source):
    entry, category = ROUTES[source]
    p = profile(source)
    if not p or (source in LOCAL_CANDIDATES and p["method_hold"]) or entry not in [x["url"] for x in p["search_references"]]:
        raise ValueError("Unregistered or restricted browser route")
    host = urlsplit(entry).netloc
    return dict(source_id=source, entry=entry, host=host,
                scope=dict(source=host, query=entry, category=category, filters={}, sort="native head; ordering unqualified"),
                config=dict(mode="newest_overlap", start_from_head=True, qualified=False,
                            proof="Owner-supplied browser HTML, 2026-12-16; live access and chronology not qualified"))


def one(nodes):
    if len(nodes) != 1:
        raise ValueError("Expected one bound field")
    return nodes[0]


def native(href, r):
    u = urlsplit(urljoin(r["entry"], href or ""))
    if u.scheme != "https" or u.netloc != r["host"]:
        raise ValueError("Outside native host")
    source = r["source_id"]
    if source in ("bazar-lu", "hinnavaatlus"):
        q = parse_qs(u.query, strict_parsing=True)
        if source == "bazar-lu":
            if u.path.lower() != "/scripts/sql.exe" or set(q) - {"SqlDB", "Sql", "item", "c"} or q.get("SqlDB") != ["bazar"] or q.get("Sql") != ["Annonce.phs"]:
                raise ValueError("Not an advertisement")
            ident = one(q.get("item", []))
            if "c" in q and not re.fullmatch(r"\d+", one(q["c"])):
                raise ValueError("Unexpected category token")
        else:
            if u.path != "/viewtopic.php" or set(q) != {"t"}:
                raise ValueError("Not a topic")
            ident = one(q["t"])
        if not re.fullmatch(r"\d+", ident):
            raise ValueError("Invalid identity")
    else:
        pattern = {"hardwarehalle": r"/en/inserate/(\d+)-[^/]+/?", "soov": r"/(\d+)-[^/]+/details\.html", "maltapark": r"/item/details/(\d+)/?"}[source]
        m = re.fullmatch(pattern, u.path)
        if not m or u.query:
            raise ValueError("Not a native advertisement")
        ident = m[1]
    return urlunsplit((u.scheme, u.netloc, u.path, u.query, "")), ident


def amount(value, source):
    value = " ".join(value.split())
    if source in ("hardwarehalle", "maltapark"):
        m = re.fullmatch(r"€\s*(\d+|\d{1,3}(?:,\d{3})+)(?:\.(\d{2}))?", value)
        group = ","
    elif source == "soov":
        m = re.fullmatch(r"(\d+)(?:\.(\d{2}))?\s*€", value)
        group = " "
    elif source == "bazar-lu":
        m = re.fullmatch(r"(\d+|\d{1,3}(?: \d{3})+)(?:,(\d{2}))?\s*€", value)
        group = " "
    else:
        return None
    if not m:
        return None
    d = Decimal(m[1].replace(group, "") + ("." + m[2] if m[2] else ""))
    # Conservative placeholder hold. The price remains unknown, not zero.
    return str(d) if d > 1 else None


def cards(dom, source):
    if source == "hardwarehalle":
        return [n for n in cls(dom, "lcard") if n.tag == "a"]
    if source == "soov":
        return [n for n in cls(dom, "item-list") if cls(n, "item-details")]
    if source == "bazar-lu":
        return cls(dom, "search_result_entry")
    if source == "maltapark":
        return [n for n in cls(dom, "content") if cls(n, "pricerow")]
    return [n for n in cls(dom, "topictitle") if n.tag == "a"]


def fields(card, r):
    source = r["source_id"]
    if source == "hardwarehalle":
        a = card
        body = one(cls(card, "lcard-body"))
        title = text(one(body.xpath('./span[@style="font-weight:600;line-height:1.35"]')))
        if title != one(one(cls(card, "lcard-img")).xpath('./img/@alt')):
            raise ValueError("Image/title disagreement")
        pn = cls(body, "price")
    elif source == "soov":
        heading = one(cls(card, "add-title"))
        if text(one(cls(heading, "thin"))) != "Müüa:":
            raise ValueError("Not a sale listing")
        a = one(heading.xpath('./a[@href]'))
        title = text(a)
        if card.get("id") != "L" + native(a.get("href"), r)[1]:
            raise ValueError("Card ID disagreement")
        pn = cls(card, "item-price")
        mobile = cls(card, "mobile-price")
        if len(pn) != 1 or len(mobile) != 1 or text(pn[0]) != text(mobile[0]):
            pn = []  # never admit mismatched or uncorroborated prices
    elif source == "bazar-lu":
        a = one(cls(card, "annonces_entry_link"))
        title = text(one(cls(a, "search_result_entry_desc_title")))
        pn = cls(a, "search_result_entry_info_price")
    elif source == "maltapark":
        a = one([n for n in cls(card, "header") if n.tag == "a"])
        title = text(a)
        pn = cls(one(cls(card, "pricerow")), "price")
    else:
        a = card
        spans = a.xpath('./span[1]')
        if len(spans) != 1 or text(spans[0]) not in ("M:", "M/V:"):
            raise ValueError("Not a sale topic")
        title = " ".join(" ".join(a.xpath('./text()')).split())
        pn = []
    url, ident = native(a.get("href"), r)
    title = redact_title(title)
    if not title:
        raise ValueError("Empty title")
    price = amount(text(pn[0]), source) if len(pn) == 1 else None
    return url, ident, title, price


def extract(body, r, stamp, proof):
    from lxml import html
    dom = html.fromstring(body)
    nodes = cards(dom, r["source_id"])
    rows = {}; conflicts = set(); bad = 0; duplicates = 0
    for card in nodes:
        try:
            url, ident, title, price = fields(card, r)
            material = dict(title=title, category_hint=r["scope"]["category"], price_admission="withheld")
            if price is not None:
                material.update(price=price, currency="EUR", price_admission="corroborated")
            if ident in conflicts or ident in rows:
                duplicates += 1
                if ident in rows and rows[ident]["material"] != material:
                    del rows[ident]; conflicts.add(ident)
                continue
            rows[ident] = dict(url=url, listing_id=ident, identity_proof="Native card-bound URL and observed ID token",
                               retrieved_utc=stamp, observed_utc=None, evidence=proof+"#"+ident, material=material)
        except (ValueError, TypeError, AttributeError, ArithmeticError):
            bad += 1
    data = list(rows.values())
    return dict(scope=r["scope"], request_cursor=None, next_cursor=None, exhausted=False, status="partial",
                proof=proof, observations=data, promoted_keys=[]), dict(cards=len(nodes), parsed=len(data), rejected=bad,
                duplicates=duplicates, conflicts=len(conflicts), priced=sum("price" in row["material"] for row in data),
                ordering_qualified=False)
