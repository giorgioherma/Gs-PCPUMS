"""C04 ParuVendu, Vavato and OLUX bounded head parsers.

Selectors and hydration bindings derived from C04 structural receipt 49721078055.
These are partial heads: no original posting date, complete coverage or
authorization to poll is asserted. No network in this module.
"""
import json
import re
from decimal import Decimal
from urllib.parse import urljoin, urlsplit, urlunsplit
from acquisition_benelux import cls, text
from acquisition_text import redact_title
from eu_sources import profile

SOURCES = {
    "paruvendu": ("www.paruvendu.fr", r"/annonces/high-tech/[^/]+/([0-9]+[A-Z0-9]+)", "mixed-computers"),
    "vavato": ("www.vavato.com", r"/[a-z]{2}/l/[^/]+-(A\d+-\d+-\d+)", "desktop"),
    "olux": ("olux.lu", r"/fr/electronique/[^/]+-(\d+)", "mixed-electronics"),
}


def route(source):
    host, _, category = SOURCES[source]
    p = profile(source)
    if p["method_hold"]:
        raise ValueError("Restricted route")
    url = p["search_references"][0]["url"]
    if urlsplit(url).scheme != "https" or urlsplit(url).netloc != host:
        raise ValueError("Research route changed")
    return dict(source_id=source, entry=url, host=host,
                scope=dict(source=host, query=url, category=category, filters={},
                           sort="native head; newest unqualified"),
                config=dict(mode="newest_overlap", start_from_head=True, qualified=False,
                            proof="C04 current head card/native link binding; newest unqualified"))


def identity(href, r):
    if not isinstance(href, str):
        raise ValueError("Missing native listing URL")
    u = urlsplit(urljoin(r["entry"], href))
    m = re.fullmatch(SOURCES[r["source_id"]][1], u.path)
    if u.scheme != "https" or u.netloc != r["host"] or not m:
        raise ValueError("Non-native listing URL")
    return urlunsplit((u.scheme, u.netloc, u.path, u.query, "")), m[1]


def eur_amount(value):
    """Single positive explicit amount; never parse bids, ranges or negotiation."""
    s = " ".join(value.split())
    m = re.fullmatch(r"(?:€\s*(?P<a>[\d., ]+)|(?P<b>[\d., ]+)\s*(?:€|EUR))", s, re.I)
    if not m:
        return None
    n = (m["a"] or m["b"]).strip()
    if not re.fullmatch(r"(?:\d+|\d{1,3}(?: \d{3})+|\d{1,3}(?:\.\d{3})+)(?:,\d{1,2})?", n):
        return None
    d = Decimal(n.replace(" ", "").replace(".", "").replace(",", "."))
    return str(d) if d > 0 else None


def clean(s):
    return redact_title(" ".join(s.split())) if isinstance(s, str) else ""


def anchors(node, r):
    links = []
    for a in node.xpath(".//a[@href]"):
        try:
            url, ident = identity(a.get("href"), r)
        except ValueError:
            continue
        links.append((a, url, ident))
    return links


def row(url, ident, title, r, stamp, proof, amount=None, terms=None):
    if not title:
        raise ValueError("Missing title")
    material = dict(title=title, category_hint=r["scope"]["category"])
    if amount is not None:
        material.update(price=amount, currency="EUR")
    if terms is not None:
        material["terms"] = terms
    return dict(url=url, listing_id=ident, identity_proof="native card link and bound title",
                retrieved_utc=stamp, observed_utc=None, evidence=proof+"#"+ident, material=material)


def safe_shape(n):
    return n.tag+"."+".".join(c for c in (n.get("class") or "").split()
                               if re.fullmatch(r"[\w-]{1,100}", c))


def extract(body, r, stamp, proof):
    from collections import Counter
    from lxml import html
    dom = html.fromstring(body)
    source = r["source_id"]
    rows, conflicts = {}, set()
    stats = dict(cards=0, parsed=0, rejected=0, duplicates=0, conflicts=0, priced=0,
                 price_fields=0, ordering_qualified=False, hidden_class_ancestors=0,
                 title_attribute_matches=0, structured_rows=0, unbound=0,
                 current_bid_fields=0, selected_sort=[], price_candidate_shapes={})
    shape_counts = Counter()
    def admit(rec):
        ident = rec["listing_id"]
        if ident in conflicts:
            stats["duplicates"] += 1
        elif ident in rows:
            stats["duplicates"] += 1
            if rows[ident]["material"] != rec["material"]:
                conflicts.add(ident)
                del rows[ident]
        else:
            rows[ident] = rec

    if source == "vavato":
        # Exact native title anchor class combination and hydration displayId match.
        linked = {}
        for a in dom.xpath('//a[@href and contains(concat(" ",normalize-space(@class)," ")," heading-6 ") and contains(concat(" ",normalize-space(@class)," ")," line-clamp-2 ")]'):
            try:
                url, ident = identity(a.get("href"), r)
                title = clean(text(a))
                if not title:
                    raise ValueError("Empty title")
                stats["cards"] += 1
                if ident in linked:
                    stats["duplicates"] += 1
                    if linked[ident][1] != title:
                        conflicts.add(ident)
                else:
                    linked[ident] = (url, title)
            except (ValueError, TypeError, AttributeError):
                stats["rejected"] += 1
        scripts = dom.xpath('//script[@id="__NEXT_DATA__"]')
        if len(scripts) != 1:
            raise ValueError("Missing unique hydration")
        try:
            items = json.loads(scripts[0].text)["props"]["pageProps"]["lotsData"]["results"]
        except (KeyError, TypeError, ValueError) as e:
            raise ValueError("Lot array changed") from e
        if not isinstance(items, list):
            raise ValueError("Lot array changed")
        stats["structured_rows"] = len(items)
        bound = set()
        for item in items:
            try:
                ident = item["displayId"]
                if not isinstance(ident, str) or not re.fullmatch(r"A\d+-\d+-\d+", ident):
                    raise ValueError("Invalid native lot ID")
                if ident not in linked:
                    stats["unbound"] += 1
                    continue
                if ident in conflicts:
                    continue
                url, title = linked[ident]
                if not clean(item.get("title")) or clean(item["title"]).casefold() != title.casefold():
                    raise ValueError("Structured/card title disagreement")
                bound.add(ident)
                stats["current_bid_fields"] += int(item.get("currentBidAmount") is not None)
                # A bid, even numeric, is not a fixed asking price.
                admit(row(url, ident, title, r, stamp, proof, terms="Auction lot; bid and fees require separate review"))
            except (KeyError, ValueError, TypeError, AttributeError):
                stats["rejected"] += 1
        stats["visible_only"] = len(set(linked)-bound)

    else:
        token = "debarras-annonce" if source == "paruvendu" else "listing-card"
        cards = cls(dom, token)
        stats["cards"] = len(cards)
        for card in cards:
            try:
                links = anchors(card, r)
                ids = {i for _, _, i in links}
                if len(ids) != 1:
                    raise ValueError("Card must have one native ID")
                ident = next(iter(ids))
                stats["hidden_class_ancestors"] += int(bool(card.xpath('ancestor::*[@hidden or contains(concat(" ",normalize-space(@class)," ")," hidden ")]')))
                amount = None
                if source == "olux":
                    candidates = [(a, u) for a, u, i in links if "group" in (a.get("class") or "").split()
                                  and len(a.xpath(".//h3")) == 1]
                    if len(candidates) != 1:
                        raise ValueError("Missing unique native title link")
                    a, url = candidates[0]
                    title = clean(text(a.xpath(".//h3")[0]))
                    pn = [n for n in a.xpath(".//p") if {"absolute","bottom-2","left-3","z-30","text-base","font-text","font-bold","text-white"}.issubset(set((n.get("class") or "").split()))]
                    stats["price_fields"] += int(len(pn) == 1)
                    if len(pn) == 1:
                        amount = eur_amount(text(pn[0]))
                        shape_counts[safe_shape(pn[0]) + (":explicit_eur" if amount is not None else ":other")] += 1
                else:
                    # Native image anchor title is a candidate, not enough alone:
                    # require corroborating visible text in the same card.
                    choices = {clean(a.get("title")) for a, _, _ in links}
                    choices = {t for t in choices if t and not re.fullmatch(r"(?:voir|photo|image|annonce|détail|details)(?:\s+.*)?", t, re.I)}
                    visible = {clean(text(n)).casefold() for n in card.xpath(".//*[self::div or self::span or self::p or self::a]")}
                    matched = {t for t in choices if t.casefold() in visible}
                    if len(matched) != 1:
                        raise ValueError("No unique corroborated anchor title")
                    title = next(iter(matched))
                    stats["title_attribute_matches"] += 1
                    url = next(u for a, u, _ in links if clean(a.get("title")) == title)
                    # Inspect exact EUR leaf shapes for coordinator; do not admit
                    # price from arbitrary text until a dedicated field is proven.
                    for n in card.xpath(".//*[self::div or self::span or self::p]"):
                        if eur_amount(text(n)) is not None and not any(eur_amount(text(k)) is not None for k in n.xpath("./*")):
                            shape_counts[safe_shape(n)] += 1
                admit(row(url, ident, title, r, stamp, proof, amount))
            except (ValueError, TypeError, AttributeError, ArithmeticError, StopIteration):
                stats["rejected"] += 1

    observations = list(rows.values())
    stats.update(parsed=len(observations), conflicts=len(conflicts),
                 priced=sum("price" in x["material"] for x in observations),
                 price_candidate_shapes=dict(shape_counts))
    return dict(scope=r["scope"], request_cursor=None, next_cursor=None,
                exhausted=False, status="partial", proof=proof, observations=observations,
                promoted_keys=[]), stats
