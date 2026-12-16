"""C02 provisional native-link parser, no network or activation.

Uses only observed native detail URL patterns and explicit semantic headings.
Unverified price selectors and chronology are deliberately not inferred.
"""
import re
from decimal import Decimal
from urllib.parse import urljoin, urlsplit, urlunsplit
from acquisition_text import redact_title
from acquisition_benelux import text
from eu_sources import profile

SOURCES = {
    "quoka": ("www.quoka.de", r"^/anzeigen/.+/anzeige/[^/]+/([^/]+)\.html$", "pcs", "desktop"),
    "hood": ("www.hood.de", r"^/i/[^/]+-(\d+)\.htm$", "pcs", "desktop"),
    "hardwarehalle": ("hardwarehalle.com", r"^/(?:en/)?inserate/(\d+)-[^/]+/?$", "components", "misc-components"),
}

def route(source):
    host, _, label, category = SOURCES[source]
    p = profile(source)
    if p["method_hold"]:
        raise ValueError("Restricted route")
    url = next(x["url"] for x in p["search_references"] if x["label"] == label)
    if urlsplit(url).netloc != host:
        raise ValueError("Route changed")
    return dict(source_id=source, entry=url, host=host,
                scope=dict(source=host, query=url, category=category, filters={},
                           sort="native head; newest unqualified"),
                config=dict(mode="newest_overlap", start_from_head=True, qualified=False,
                            proof="Native detail path from pinned research; live card binding required"))

def identity(value, r):
    if not isinstance(value, str) or not value:
        raise ValueError("Missing native URL")
    u = urlsplit(urljoin(r["entry"], value))
    m = re.fullmatch(SOURCES[r["source_id"]][1], u.path)
    if u.scheme != "https" or u.netloc != r["host"] or not m:
        raise ValueError("Foreign or invalid listing URL")
    return urlunsplit((u.scheme,u.netloc,u.path,u.query,"")), m[1]

def fixed_price(value, source):
    """Only explicit fixed-sale labeled values; no bids, old prices or shipping."""
    value = " ".join(value.split())
    if source == "hardwarehalle":
        m = re.fullmatch(r"(?:Buy now|Fixed price)\s*:?\s*€\s*(\d+|\d{1,3}(?:,\d{3})+)(?:\.(\d{1,2}))?",value,re.I)
        sep = ","
    else:
        m = re.fullmatch(r"(?:Festpreis|Sofort[- ]?Kaufen)\s*:?\s*(\d+|\d{1,3}(?:[. ]\d{3})+)(?:,(\d{1,2}))?\s*(?:€|EUR)",value,re.I)
        sep = "."
    if not m:
        return None
    d = Decimal(m[1].replace(sep,"").replace(" ","")+("." + m[2] if m[2] else ""))
    return str(d) if d > 0 else None

def extract(body, r, stamp, proof):
    from lxml import html
    dom = html.fromstring(body)
    links = {}
    for a in dom.xpath("//a[@href]"):
        try:
            url, ident = identity(a.get("href"), r)
        except ValueError:
            continue
        links.setdefault(ident, []).append((a,url))
    rows = []
    rejected = duplicates = conflicts = 0
    for ident, anchors in links.items():
        candidates = []
        for a,url in anchors:
            headings = a.xpath(".//h2|.//h3|ancestor::h2[1]|ancestor::h3[1]")
            if len(headings) != 1:
                continue
            title = redact_title(text(headings[0]))
            if not title:
                continue
            # Select the largest nearby block containing only this native ID.
            block = a
            for n in list(a.iterancestors())[:5]:
                if n.tag in ("html","body","main","nav","footer","header"):
                    break
                ids = set()
                for link in n.xpath(".//a[@href]"):
                    try: ids.add(identity(link.get("href"),r)[1])
                    except ValueError: pass
                if ids != {ident}: break
                block = n
            # Do not guess price selectors. Only a complete explicitly labeled leaf.
            prices = set()
            for node in block.xpath(".//*[not(*)]"):
                value = fixed_price(text(node),r["source_id"])
                if value is not None: prices.add(value)
            price = next(iter(prices)) if len(prices)==1 else None
            candidates.append((url,title,price))
        if not candidates:
            rejected += 1
            continue
        duplicates += len(candidates)-1
        if len({(t,p) for _,t,p in candidates}) != 1:
            conflicts += 1
            continue
        url,title,price = candidates[0]
        material = dict(title=title, category_hint=r["scope"]["category"])
        if price is not None: material.update(price=price,currency="EUR")
        rows.append(dict(url=url,listing_id=ident,identity_proof="native detail path with unique linked heading",
                         retrieved_utc=stamp,observed_utc=None,evidence=proof+"#"+ident,material=material))
    return dict(scope=r["scope"],request_cursor=None,next_cursor=None,exhausted=False,
                status="partial",proof=proof,observations=rows,promoted_keys=[]), dict(
                native_ids=len(links),parsed=len(rows),rejected=rejected,duplicates=duplicates,
                conflicts=conflicts,priced=sum("price" in x["material"] for x in rows),
                ordering_qualified=False)
