"""Shared public CollectionPage/ItemList adapter for Nordic classifieds.
Caller supplies current HTML. No network, private APIs, pagination or enablement.
"""
import json
import re
from decimal import Decimal
from urllib.parse import urljoin,urlsplit,urlunsplit
import discovery_index as di
from eu_sources import profile
from acquisition_text import redact_title

MARKETS={"blocket":("www.blocket.se","SEK"),"dba":("www.dba.dk","DKK"),"tori":("www.tori.fi","EUR")}
ITEM=re.compile(r"^/recommerce/forsale/item/(\d+)/?$")

def route(source,category="components"):
    if source not in MARKETS or category not in ("components","desktop"):
        raise ValueError("Unsupported Nordic source/category")
    p=profile(source)
    if p["method_hold"]:
        raise ValueError("Restricted route")
    url=next(r["url"] for r in p["search_references"] if r["label"]==category)
    host,currency=MARKETS[source]
    if urlsplit(url).hostname!=host:
        raise ValueError("Research route changed")
    # Keep the existing host-based identity namespace. Never merge cross-country IDs.
    return dict(source_id=source,host=host,currency=currency,entry=url,
        scope=dict(source=host,query=url,category="misc-components" if category=="components" else "desktop",filters={},sort="native category order unqualified"),
        config=dict(mode="newest_overlap",start_from_head=True,qualified=False,
                    proof="Live public CollectionPage ItemList structure; chronological order not established"))

def _url(value,r):
    if not isinstance(value,str):
        raise ValueError("Missing item URL")
    u=urlsplit(urljoin(r["entry"],value))
    m=ITEM.fullmatch(u.path)
    if u.scheme!="https" or u.netloc!=r["host"] or u.query or u.fragment or not m:
        raise ValueError("Item URL outside route")
    return urlunsplit((u.scheme,u.netloc,u.path.rstrip("/"),"","")),m[1]

def _price(value):
    # JSON-LD decimal grammar, independent of displayed locale format.
    if not isinstance(value,str) or not re.fullmatch(r"[0-9]+(?:\.[0-9]{1,2})?",value):
        return None
    d=Decimal(value)
    return str(d) if d>0 else None

def _clean(value):
    return redact_title(" ".join(value.split()))

def extract(body,r,stamp,proof):
    from lxml import html
    dom=html.fromstring(body)
    lists=[]
    for node in dom.xpath('//script[@type="application/ld+json"]'):
        try:
            root=json.loads(node.text or "")
        except ValueError:
            continue
        for doc in root if isinstance(root,list) else [root]:
            if isinstance(doc,dict) and doc.get("@type")=="CollectionPage":
                entity=doc.get("mainEntity")
                if isinstance(entity,dict) and entity.get("@type")=="ItemList" and isinstance(entity.get("itemListElement"),list):
                    lists.append(entity)
    cards={}
    duplicates=0
    for node in dom.xpath('//article[contains(concat(" ",normalize-space(@class)," ")," sf-search-ad ")]'):
        links=node.xpath('.//a[contains(concat(" ",normalize-space(@class)," ")," sf-search-ad-link ")]/@href')
        if len(links)!=1:
            continue
        try:url,ident=_url(links[0],r)
        except ValueError:continue
        if ident in cards:
            duplicates+=1
        cards[ident]=node
    rows=[];bad=0;seen=set();positions=[];title_visible=0;price_visible=0;unpriced=0
    entries=lists[0]["itemListElement"] if len(lists)==1 else []
    for entry in entries:
        try:
            if entry["@type"]!="ListItem" or type(entry["position"]) is not int:
                raise ValueError("Wrong list item")
            product=entry["item"]
            if product["@type"]!="Product":
                raise ValueError("Wrong product")
            url,ident=_url(product["url"],r)
            title=_clean(product["name"])
            if not title or ident in seen or ident not in cards:
                raise ValueError("Unbound or duplicate product")
            seen.add(ident);positions.append(entry["position"])
            material=dict(title=title,currency=r["currency"],category_hint=r["scope"]["category"])
            offer=product.get("offers")
            price=None
            if isinstance(offer,dict) and offer.get("@type")=="Offer" and offer.get("priceCurrency")==r["currency"]:
                price=_price(offer.get("price"))
            if price is not None:
                material["price"]=price
            else:
                unpriced+=1
            if r["scope"]["category"]=="desktop" and isinstance(product.get("description"),str):
                material["description"]=_clean(product["description"])[:8000]
            text=" ".join(cards[ident].text_content().split())
            if title.casefold() in text.casefold():
                title_visible+=1
            # This is corroboration only, not a second valuation parser.
            # Ignore all non-price text; decimal/grouped forms may differ.
            if price is not None:
                tokens=re.findall(r"(?<!\d)(\d[\d .,\u00a0]*?)\s*(?:kr\.?|SEK|DKK|EUR|€)(?!\w)",text,re.I)
                for token in tokens:
                    try:
                        s=token.replace(" ","").replace("\u00a0","")
                        if r["currency"]=="DKK":s=s.replace(".","").replace(",",".")
                        elif "," in s and "." not in s:s=s.replace(",",".")
                        if Decimal(s)==Decimal(price):
                            price_visible+=1;break
                    except ArithmeticError:pass
            rows.append(dict(url=url,listing_id=ident,identity_proof="observed Nordic item URL and matching public article",
                retrieved_utc=stamp,observed_utc=None,evidence=proof+"#"+ident,material=material))
        except (KeyError,TypeError,AttributeError,ValueError):
            bad+=1
    complete=bool(rows and len(lists)==1 and bad==0 and duplicates==0 and len(seen)==len(cards)
                  and positions==sorted(set(positions)))
    return dict(scope=r["scope"],request_cursor=None,next_cursor=None,exhausted=False,
                status="complete" if complete else "partial",proof=proof,observations=rows,promoted_keys=[]), \
        dict(collection_lists=len(lists),structured_items=len(entries),dom_ids=len(cards),parsed=len(rows),
             rejected=bad,duplicate_dom_ids=duplicates,unpriced=unpriced,visible_title_matches=title_visible,
             visible_price_matches=price_visible,ordering_qualified=False)
