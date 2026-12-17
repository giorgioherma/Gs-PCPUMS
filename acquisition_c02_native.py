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

def token_nodes(node, token):
    return node.xpath('descendant-or-self::*[contains(concat(" ",normalize-space(@class)," "),$token)]',
                      token=" "+token+" ")

def native_links(node,r):
    out=[]
    for a in node.xpath("descendant-or-self::a[@href]"):
        try: url,ident=identity(a.get("href"),r)
        except ValueError: continue
        out.append((a,url,ident))
    return out

def unique_block(a,ident,r):
    block=a
    for n in list(a.iterancestors())[:5]:
        if n.tag in ("html","body","main","nav","footer","header"):
            break
        if {i for _,_,i in native_links(n,r)} != {ident}: break
        block=n
    return block

def clean_title(value):
    value=redact_title(value)
    if not value or re.search(r"€|\bEUR\b|^(?:photo|image|details|mehr|buy now|view|ansehen|bild)$",value,re.I):
        return None
    return value

def sale_price(block,price_node,source):
    """Price field observed live; admit only when fixed sale type is explicit."""
    raw=text(price_node)
    label=text(block)
    if re.search(r"\b(?:current bid|starting bid|auction|auktion|gebot|mindestgebot|ab|from|VB|verhandlungsbasis)\b",label,re.I):
        return None
    if source=="hood":
        if not re.search(r"\b(?:Festpreis|Sofort[- ]?Kaufen|Sofortkauf)\b",label,re.I):
            offers=price_node.xpath('ancestor::*[@itemprop="offers" and (@itemtype="http://schema.org/Offer" or @itemtype="https://schema.org/Offer")][1]')
            if len(offers)!=1 or offers[0] not in block.iterdescendants():return None
            offer=offers[0]
            if price_node.get("itemprop")!="price" or offer.xpath('.//*[@itemprop="price"]')!=[price_node]:return None
            if offer.xpath('.//*[@itemprop="priceCurrency"]/@content')!=["EUR"] or not offer.xpath('.//*[@itemprop="inventoryLevel"]'):return None
            if price_node.xpath('ancestor-or-self::del|ancestor-or-self::s|ancestor-or-self::strike|ancestor-or-self::*[@hidden or @aria-hidden="true"]'):return None
            visible=fixed_price("Festpreis "+raw,source)
            machine=price_node.get("content", "")
            if not visible or not re.fullmatch(r"\d+(?:\.\d{1,2})?",machine) or Decimal(visible)!=Decimal(machine):return None
            return visible
        return fixed_price("Festpreis "+raw,source)
    if source=="hardwarehalle":
        if not re.search(r"\b(?:Buy now|Buy it now|Fixed price|Sofortkauf|Festpreis)\b",label,re.I):return None
        return fixed_price("Buy now "+raw,source)
    return None

def extract(body, r, stamp, proof):
    from lxml import html
    dom=html.fromstring(body)
    source=r["source_id"]
    links={}
    for a,url,ident in native_links(dom,r):
        links.setdefault(ident,[]).append((a,url))
    rows={}
    conflicts=set()
    rejected=duplicates=price_fields=untyped_prices=0
    if source=="hood":
        # Observed in live receipt 49721045525: iProductGridItem, iGridTitle, iPrice.
        groups=[]
        for block in token_nodes(dom,"iProductGridItem"):
            native=native_links(block,r)
            if len({i for _,_,i in native})!=1:
                rejected+=1;continue
            groups.append((native[0][2],native[0][1],block))
    else:
        groups=[]
        for ident,anchors in links.items():
            blocks={}
            for a,url in anchors:
                block=unique_block(a,ident,r)
                blocks.setdefault(block,(ident,url,block))
            groups.extend(blocks.values())
    for ident,url,block in groups:
        native=native_links(block,r)
        if source=="hood":
            titles=token_nodes(block,"iGridTitle")
            title=clean_title(text(titles[0])) if len(titles)==1 else None
            prices=token_nodes(block,"iPrice")
        elif source=="hardwarehalle":
            # span.price observed live. Require the title to be semantically associated
            # with the same single-ID block; do not infer a site-specific title class.
            prices=[n for n in token_nodes(block,"price") if n.tag=="span"]
            headings=[clean_title(text(n)) for n in block.xpath("descendant-or-self::h2|descendant-or-self::h3|descendant-or-self::h4|descendant-or-self::h5|descendant-or-self::h6")]
            headings={x for x in headings if x}
            if len(headings)==1:title=next(iter(headings))
            elif headings:title=None
            else:
                candidates=set()
                for a,_,_ in native:
                    for raw in [a.get("title"),a.get("aria-label")]:
                        if raw:
                            t=clean_title(raw)
                            if t:candidates.add(t)
                    if not a.xpath(".//*"):
                        t=clean_title(text(a))
                        if t:candidates.add(t)
                title=next(iter(candidates)) if len(candidates)==1 else None
        else:
            # Quoka first live category response denied; no new fetch or selector guess.
            prices=[]
            titles={clean_title(text(n)) for a,_,_ in native for n in a.xpath(".//h2|.//h3|ancestor::h2[1]|ancestor::h3[1]")}
            titles.discard(None)
            title=next(iter(titles)) if len(titles)==1 else None
        if not title:
            rejected+=1;continue
        material=dict(title=title,category_hint=r["scope"]["category"])
        if len(prices)==1:
            price_fields+=1
            price=sale_price(block,prices[0],source)
            if price:material.update(price=price,currency="EUR")
            else:untyped_prices+=1
        if ident in conflicts:
            duplicates+=1;continue
        if ident in rows:
            duplicates+=1
            if rows[ident]["material"]!=material:
                conflicts.add(ident);del rows[ident]
            continue
        rows[ident]=dict(url=url,listing_id=ident,identity_proof="native detail path with single-ID card title",
                         retrieved_utc=stamp,observed_utc=None,evidence=proof+"#"+ident,material=material)
    data=list(rows.values())
    return dict(scope=r["scope"],request_cursor=None,next_cursor=None,exhausted=False,
                status="partial",proof=proof,observations=data,promoted_keys=[]), dict(
                native_ids=len(links),parsed=len(data),rejected=rejected,duplicates=duplicates,
                conflicts=len(conflicts),price_fields=price_fields,untyped_prices=untyped_prices,
                priced=sum("price" in x["material"] for x in data),ordering_qualified=False)
