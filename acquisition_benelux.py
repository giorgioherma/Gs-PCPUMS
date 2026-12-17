"""Shared Benelux public-head extraction; no network, historical traversal or activation."""
import json,re
from decimal import Decimal
from urllib.parse import urljoin,urlsplit,urlunsplit
import discovery_index as di
from acquisition_text import redact_title
from eu_sources import profile

MARKETS=("marktplaats","2dehands","2ememain")
def route(source,category="gpu"):
    if source not in MARKETS or category not in ("gpu","desktop"):raise ValueError("Unsupported scope")
    p=profile(source)
    if p["method_hold"]:raise ValueError("Restricted route")
    url=p["search_references"][1 if category=="gpu" else 2]["url"]
    host=urlsplit(url).hostname
    namespace="2dehands" if source in ("2dehands","2ememain") else host
    return dict(source_id=source,entry=url,host=host,scope=dict(source=namespace,query=url,category=category,
        filters={},sort="native head; newest unqualified"),config=dict(mode="newest_overlap",start_from_head=True,
        qualified=False,proof="Public category head, responsive card/structured identity binding; no newest query proof"))

def identity(value,r):
    if not isinstance(value,str):raise ValueError("Missing native URL")
    u=urlsplit(urljoin(r["entry"],value))
    m=re.fullmatch(r"/v/[^/]+/[^/]+/(m\d+)-[^/]+/?",u.path)
    if u.scheme!="https" or u.netloc!=r["host"] or not m:raise ValueError("Non-native listing URL")
    return urlunsplit((u.scheme,u.netloc,u.path,"","")),m[1]

def price(text):
    """Visible fixed EUR amount only; no bid, giveaway or negotiation inference."""
    s=" ".join(text.split())
    m=re.fullmatch(r"€\s*(\d+|\d{1,3}(?:\.\d{3})+),(\d{2})",s)
    if not m:return None
    d=Decimal(m[1].replace(".","")+"."+m[2])
    return d if d>0 else None

def cls(node,token):
    return node.xpath('.//*[contains(concat(" ",normalize-space(@class)," "),$token)]',token=" "+token+" ")

def text(node):
    return " ".join(" ".join(node.xpath('.//text()[not(ancestor::style) and not(ancestor::script)]')).split())

def extract(body,r,stamp,proof):
    from lxml import html
    dom=html.fromstring(body)
    scripts=dom.xpath('//script[@id="__NEXT_DATA__"]')
    if len(scripts)!=1:raise ValueError("Missing unique hydration data")
    try:items=json.loads(scripts[0].text)["props"]["pageProps"]["searchRequestAndResponse"]["listings"]
    except (KeyError,TypeError,ValueError) as e:raise ValueError("Listing array changed") from e
    if not isinstance(items,list):raise ValueError("Listing array changed")
    structured={};duplicates=set();non_native=0;bad=0;types={}
    for x in items:
        if not isinstance(x,dict):bad+=1;continue
        raw=x.get("itemId")
        if not isinstance(raw,str) or not re.fullmatch(r"m\d+",raw):
            non_native+=1;continue
        try:url,ident=identity(x.get("vipUrl"),r)
        except ValueError:bad+=1;continue
        if raw!=ident:bad+=1;continue
        if ident in structured:duplicates.add(ident);continue
        structured[ident]=(url,x)
    visible={};visible_conflicts=set()
    for wrap in cls(dom,"hz-Listing-listview-content--desktop"):
        links={}
        for a in wrap.xpath(".//a[@href]"):
            try:u,i=identity(a.get("href"),r)
            except ValueError:continue
            links[i]=u
        if len(links)!=1:continue
        ident=next(iter(links))
        tn=cls(wrap,"ListingTitle_hz-Listing-title-new__nbyD0")
        pn=cls(wrap,"ListingPrice_hz-Listing-price__p3UvB")
        if len(tn)!=1 or len(pn)!=1:visible_conflicts.add(ident);continue
        value=(redact_title(text(tn[0])),price(text(pn[0])))
        if ident in visible and visible[ident]!=value:visible_conflicts.add(ident)
        else:visible[ident]=value
    rows=[];title_matches=0;price_agreements=0;price_conflicts=0;unbound=0;promotion_unknown=0
    for ident,(url,x) in structured.items():
        if ident in duplicates or ident in visible_conflicts:continue
        if ident not in visible:
            unbound+=1
            info=x.get("priceInfo")
            title=redact_title(x["title"]) if isinstance(x.get("title"),str) else ""
            if r["source_id"]=="marktplaats" and title and isinstance(info,dict) and info.get("priceType")=="FIXED" and type(info.get("priceCents")) is int and info["priceCents"]>0:
                rows.append(dict(url=url,listing_id=ident,identity_proof="native vipUrl + itemId; structured only",retrieved_utc=stamp,observed_utc=None,evidence=proof+"#"+ident,material=dict(title=title,category_hint=r["scope"]["category"],price=str((Decimal(info["priceCents"])/100).quantize(Decimal("0.01"))),currency="EUR")))
                promotion_unknown+=1
            continue
        title=redact_title(x["title"]) if isinstance(x.get("title"),str) else ""
        vt,vp=visible[ident]
        if not title or title.casefold()!=vt.casefold():bad+=1;continue
        title_matches+=1
        material=dict(title=title,category_hint=r["scope"]["category"])
        info=x.get("priceInfo")
        if isinstance(info,dict):
            typ=info.get("priceType")
            if isinstance(typ,str) and re.fullmatch(r"[A-Z_]{1,60}",typ):
                stat=types.setdefault(typ,dict(rows=0,visible_numeric=0,cent_agreement=0))
                stat["rows"]+=1;stat["visible_numeric"]+=int(vp is not None)
                cents=info.get("priceCents")
                if vp is not None and type(cents) is int and Decimal(cents)/100==vp:
                    price_agreements+=1;stat["cent_agreement"]+=1
                    # Verified live: MIN_BID also displays a numeric amount.
                    # Only explicit FIXED plus independent visible-cent match is admitted.
                    if typ=="FIXED":material.update(price=str(vp),currency="EUR")
                elif vp is not None:price_conflicts+=1
        promotion_unknown+=1
        rows.append(dict(url=url,listing_id=ident,identity_proof="native vipUrl + itemId + visible desktop title",
            retrieved_utc=stamp,observed_utc=None,evidence=proof+"#"+ident,material=material))
    # No claim of full category coverage or date/promotion semantics.
    return dict(scope=r["scope"],request_cursor=None,next_cursor=None,exhausted=False,status="partial",
        proof=proof,observations=rows,promoted_keys=[]),dict(array_rows=len(items),native_structured=len(structured),
        visible_native=len(visible),matched_titles=title_matches,parsed=len(rows),unbound_structured=unbound,
        visible_only=len(set(visible)-set(structured)),non_native=non_native,rejected=bad,
        duplicate_ids=len(duplicates),visible_conflicts=len(visible_conflicts),price_agreements=price_agreements,
        price_conflicts=price_conflicts,price_types=types,priced=sum("price" in row["material"] for row in rows),
        promotion_unknown=promotion_unknown,ordering_qualified=False)
