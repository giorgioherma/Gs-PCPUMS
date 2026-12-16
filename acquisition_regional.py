"""Verified regional HTML card boundaries; no network or activation."""
import re
from decimal import Decimal
from urllib.parse import urljoin,urlsplit,urlunsplit
import discovery_index as di
from acquisition_text import redact_title
from acquisition_benelux import cls,text
from eu_sources import profile

SOURCES={
 "bazar-bg":dict(host="bazar.bg",path=r"^/obiava-(\d+)/[^/]+/?$",container="listItemContainer",anchor="listItemLink",currency="EUR",component="components",desktop="desktops"),
 "sprzedajemy":dict(host="sprzedajemy.pl",path=r"^/[^/]+-nr(\d+)/?$",container="element",anchor="offerLink",currency="PLN",component="components",desktop="desktops"),
 "hyperinzerce":dict(host="pocitace.hyperinzerce.cz",path=r"^/[^/]+/inzerat/(\d+)-[^/]+/?$",container="c-ad-list__item",anchor="c-ad-list__item-name",currency="CZK",component="components",desktop="desktop"),
}

def route(source,category="components"):
    if source not in SOURCES or category not in ("components","desktops"):raise ValueError("Unsupported scope")
    cfg=SOURCES[source];p=profile(source)
    if p["method_hold"]:raise ValueError("Restricted route")
    url=next(x["url"] for x in p["search_references"] if x["label"]==cfg["component" if category=="components" else "desktop"])
    if urlsplit(url).netloc!=cfg["host"]:raise ValueError("Route changed")
    return dict(source_id=source,entry=url,host=cfg["host"],
        scope=dict(source=cfg["host"],query=url,category="misc-components" if category=="components" else "desktop",
        filters={},sort="native head; newest unqualified"),
        config=dict(mode="newest_overlap",start_from_head=True,qualified=False,
        proof="Verified public card containment and native path token; chronology and promotion unqualified"))

def identity(value,r):
    if not isinstance(value,str):raise ValueError("Missing card href")
    u=urlsplit(urljoin(r["entry"],value));m=re.fullmatch(SOURCES[r["source_id"]]["path"],u.path)
    if u.scheme!="https" or u.netloc!=r["host"] or not m:raise ValueError("Non-native listing URL")
    # Keep query semantics unless a source-specific tracking rule is verified.
    return urlunsplit((u.scheme,u.netloc,u.path,u.query,"")),m[1]

def fixed_price(value,source):
    value=" ".join(value.split())
    currency={"bazar-bg":r"(?:€|EUR)","sprzedajemy":r"zł","hyperinzerce":r"Kč"}[source]
    # Explicit native currency, complete groups, positive single amount.
    m=re.fullmatch(r"(\d+|\d{1,3}(?: \d{3})+)(?:\s*,(\d{1,2}))?\s*"+currency,value,re.I)
    if not m:return None
    d=Decimal(m[1].replace(" ","")+("."+m[2] if m[2] else ""))
    return str(d) if d>0 else None

def extract(body,r,stamp,proof):
    from lxml import html
    dom=html.fromstring(body);source=r["source_id"];cfg=SOURCES[source]
    cards=dom.xpath('descendant-or-self::*[contains(concat(" ",normalize-space(@class)," "),$token)]',token=" "+cfg["container"]+" ")
    rows={};conflicts=set();promoted=set();bad=0;duplicates=0;dates=0;price_fields=0;unknown_shapes={}
    for card in cards:
        try:
            anchors=[a for a in cls(card,cfg["anchor"]) if a.tag=="a"]
            if source=="sprzedajemy":
                # Image link and title link share ID; bind only the latter to h2.
                anchors=[a for a in anchors if a.xpath('ancestor::h2[contains(concat(" ",normalize-space(@class)," ")," title ")]')]
            if len(anchors)!=1:raise ValueError("Missing unique native title/card link")
            a=anchors[0];url,ident=identity(a.get("href"),r)
            if source=="bazar-bg":
                if a.get("data-id")!=ident:raise ValueError("Conflicting data-id")
                titles=[n for n in cls(a,"title") if n.tag=="span"]
                if len(titles)!=1:raise ValueError("Missing card title")
                title=text(titles[0])
            else:title=text(a)
            title=redact_title(title)
            if not title:raise ValueError("Empty card title")
            material=dict(title=title,category_hint=r["scope"]["category"])
            if source=="bazar-bg":
                pn=cls(a,"price");curr=cls(a,"currency")
                price_fields+=int(len(pn)==1)
                if len(pn)==1:
                    value=text(pn[0])
                    if len(curr)==1 and not cls(pn[0],"currency"):value+=" "+text(curr[0])
                    amount=fixed_price(value,source)
                    if amount:material.update(price=amount,currency=cfg["currency"])
                    else:
                        shape=re.sub(r"\d","9",value) if re.fullmatch(r"[\d\s.,€]+",value) else "other/nonfixed"
                        unknown_shapes[shape]=unknown_shapes.get(shape,0)+1
                dates+=int(len(cls(a,"date"))==1)
                if "listTop" in a.get("class","").split():promoted.add(ident)
            else:
                token="price" if source=="sprzedajemy" else "c-ad-list__item-price"
                tag="span" if source=="sprzedajemy" else "div"
                pn=[n for n in cls(card,token) if n.tag==tag]
                price_fields+=int(len(pn)==1)
                if len(pn)==1:
                    value=text(pn[0])
                    amount=fixed_price(value,source)
                    if amount:material.update(price=amount,currency=cfg["currency"])
                    else:unknown_shapes["other/nonfixed"]=unknown_shapes.get("other/nonfixed",0)+1
                if source=="sprzedajemy":
                    dates+=int(len([n for n in cls(card,"time") if n.tag=="time"])==1)
            # Original publication, availability and transaction condition remain unverified.
            if ident in conflicts:duplicates+=1;continue
            if ident in rows:
                duplicates+=1
                if rows[ident]["material"]!=material:
                    conflicts.add(ident);del rows[ident]
                continue
            rows[ident]=dict(url=url,listing_id=ident,identity_proof="native card title link and observed path token",
                retrieved_utc=stamp,observed_utc=None,evidence=proof+"#"+ident,material=material)
        except (ValueError,TypeError,AttributeError,ArithmeticError):bad+=1
    data=list(rows.values())
    promo=[di.identity(x["url"],x["listing_id"],x["identity_proof"])["key"] for x in data if x["listing_id"] in promoted]
    return dict(scope=r["scope"],request_cursor=None,next_cursor=None,exhausted=False,status="partial",
        proof=proof,observations=data,promoted_keys=promo),dict(cards=len(cards),parsed=len(data),rejected=bad,
        duplicate_cards=duplicates,conflicting_ids=len(conflicts),price_fields=price_fields,
        priced=sum("price" in x["material"] for x in data),unknown_price_shapes=unknown_shapes,date_fields=dates,
        marked_top=len(promo),ordering_qualified=False)
