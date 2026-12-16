"""Allegro Lokalnie public category cards; URL-only pending stable offer ID proof."""
import re
from decimal import Decimal
from urllib.parse import urljoin,urlsplit,urlunsplit,parse_qsl,urlencode
import discovery_index as di
from acquisition_text import redact_title
from eu_sources import profile
from acquisition_benelux import cls,text

def route(category="components"):
    if category not in ("components","desktops"):raise ValueError("Unsupported scope")
    p=profile("allegro-lokalnie")
    if p["method_hold"]:raise ValueError("Restricted route")
    url=next(x["url"] for x in p["search_references"] if x["label"]==category)
    if urlsplit(url).netloc!="allegrolokalnie.pl":raise ValueError("Route changed")
    return dict(source_id="allegro-lokalnie",entry=url,host="allegrolokalnie.pl",
        scope=dict(source="allegro-lokalnie",query=url,category="misc-components" if category=="components" else "desktop",filters={},sort="native startingTime-desc control; ordering unqualified"),
        config=dict(mode="newest_overlap",start_from_head=True,qualified=False,
        proof="Live public mlc-itembox cards; stable offer ID and promotion chronology unqualified"))

def url_identity(value,r):
    if not isinstance(value,str):raise ValueError("Missing card href")
    u=urlsplit(urljoin(r["entry"],value))
    if u.scheme!="https" or u.netloc!=r["host"] or not re.fullmatch(r"/oferta/[^/]+/?",u.path):
        raise ValueError("Foreign or invalid listing URL")
    # navCategoryId is observed category-navigation context. Preserve other query
    # semantics, never fabricate a stable ID from the human-readable slug.
    q=parse_qsl(u.query,keep_blank_values=True)
    if q and all(k=="navCategoryId" and v.isdigit() for k,v in q):
        query=""
    else:query=u.query
    return urlunsplit((u.scheme,u.netloc,u.path,query,""))

def fixed_price(value):
    """Single positive explicit PLN display amount, no shipping/bid inference."""
    value=" ".join(value.split())
    m=re.fullmatch(r"(\d+|\d{1,3}(?: \d{3})+)(?:\s*,(\d{2}))?\s*zł",value,re.I)
    if not m:return None
    d=Decimal(m[1].replace(" ","")+("."+m[2] if m[2] else ""))
    return str(d) if d>0 else None

def extract(body,r,stamp,proof):
    from lxml import html
    dom=html.fromstring(body)
    groups=cls(dom,"listing__items")
    if len(groups)!=1:raise ValueError("Missing unique listing container")
    cards=cls(groups[0],"mlc-itembox__container")
    rows={};conflicts=set();bad=0;duplicates=0;buy_now=0;nonfixed=0;unknown=0
    types={};formats={};sort_values=[]
    for n in dom.xpath('//select/option[@selected]'):
        if n.get("value")=="startingTime-desc":sort_values.append(n.get("value"))
    for card in cards:
        try:
            anchors=[a for a in cls(card,"mlc-itembox") if a.tag=="a"]
            if len(anchors)!=1:raise ValueError("Missing card anchor")
            a=anchors[0];url=url_identity(a.get("href"),r)
            title_nodes=cls(a,"mlc-itembox__title")
            if len(title_nodes)!=1:raise ValueError("Missing title")
            title=redact_title(text(title_nodes[0]))
            if not title:raise ValueError("Empty title")
            material=dict(title=title,category_hint=r["scope"]["category"])
            offer_types=cls(a,"mlc-itembox__offer-type")
            t=set(offer_types[0].get("class","").split()) if len(offer_types)==1 else set()
            markers={v for v in t if v.startswith("mlc-itembox__offer-type--")}
            typ=next(iter(markers)).removeprefix("mlc-itembox__offer-type--") if len(markers)==1 else "unknown"
            if not re.fullmatch(r"[a-z_]{1,30}",typ):typ="unknown"
            types[typ]=types.get(typ,0)+1
            if typ=="buy_now":
                buy_now+=1
                pn=cls(a,"mlc-itembox__price__offer-price")
                amount=fixed_price(text(pn[0])) if len(pn)==1 else None
                if amount:material.update(price=amount,currency="PLN")
                else:
                    unknown+=1
                    # Numeric formatting shape only.
                    value=text(pn[0]) if len(pn)==1 else ""
                    shape=re.sub(r"\d","9",value) if re.fullmatch(r"[\d\s,zł.]+",value,re.I) else "other/missing"
                    formats[shape]=formats.get(shape,0)+1
            else:nonfixed+=1
            key=di.identity(url)["key"]
            if key in conflicts:duplicates+=1;continue
            if key in rows:
                duplicates+=1
                if rows[key]["material"]!=material:
                    conflicts.add(key);del rows[key]
                continue
            rows[key]=dict(url=url,listing_id=None,identity_proof="public offer URL; stable UUID not established",
                           retrieved_utc=stamp,observed_utc=None,evidence=proof+"#"+di.digest(url),material=material)
        except (ValueError,TypeError,AttributeError,ArithmeticError):bad+=1
    # All rows remain URL-only, no publication/promotion claims or qualified boundary.
    return dict(scope=r["scope"],request_cursor=None,next_cursor=None,exhausted=False,status="partial",
        proof=proof,observations=list(rows.values()),promoted_keys=[]),dict(cards=len(cards),parsed=len(rows),
        duplicate_cards=duplicates,conflicting_urls=len(conflicts),rejected=bad,buy_now=buy_now,
        nonfixed=nonfixed,buy_now_unknown=unknown,priced=sum("price" in x["material"] for x in rows.values()),
        offer_types=types,unknown_price_shapes=formats,selected_sort_count=len(sort_values),ordering_qualified=False,
        stable_identity_verified=False)
