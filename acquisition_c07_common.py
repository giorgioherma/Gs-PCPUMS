"""C07 source-local helpers. Existing discovery contracts; no HTTP or activation."""
import re
from decimal import Decimal
from urllib.parse import urljoin,urlsplit,urlunsplit
import discovery_index as di
from eu_sources import profile
from acquisition_text import redact_title

def route(source,category,host):
    if category not in ("components","desktop"):raise ValueError("Unsupported category")
    p=profile(source)
    if not p or p["method_hold"]:raise ValueError("Restricted route")
    entry=next(x["url"] for x in p["search_references"] if x["label"]==category)
    if urlsplit(entry).scheme!="https" or urlsplit(entry).netloc!=host:raise ValueError("Route changed")
    return dict(source_id=source,entry=entry,host=host,scope=dict(source=host,query=entry,
        category="misc-components" if category=="components" else "desktop",filters={},sort="native category order unqualified"),
        config=dict(mode="newest_overlap",start_from_head=True,qualified=False,proof="Current native category card structure; ordering unqualified"))

def text(node):
    return " ".join(" ".join(node.xpath('.//text()[not(ancestor::style) and not(ancestor::script)]')).split())

def native(value,r,pattern,stable=True):
    if not isinstance(value,str):raise ValueError("Missing item link")
    u=urlsplit(urljoin(r["entry"],value));m=re.fullmatch(pattern,u.path)
    if u.scheme!="https" or u.netloc!=r["host"] or u.query or u.fragment or not m:raise ValueError("Non-native listing URL")
    return urlunsplit((u.scheme,u.netloc,u.path,"","")),m[1] if stable else None

def amount(raw,currency,comma_group=False):
    """Single explicit positive amount with native currency; never extract from prose."""
    s=" ".join(raw.split())
    cur={"SEK":r"(?:kr\.?|SEK)","DKK":r"(?:kr\.?|DKK)","EUR":r"(?:€|EUR)"}[currency]
    m=re.fullmatch(r"(.+?)\s*"+cur,s,re.I)
    if not m:return None
    n=m[1].strip()
    groups=[r"\d+",r"\d{1,3}(?: \d{3})+"]
    if currency=="DKK":groups.append(r"\d{1,3}(?:\.\d{3})+")
    if comma_group:groups.append(r"\d{1,3}(?:,\d{3})+")
    integer="(?:"+"|".join(groups)+")"
    v=re.fullmatch("("+integer+r")(?:,(\d{1,2}))?",n)
    if not v:return None
    if "," in v[1] and v[2]:return None
    d=Decimal(re.sub(r"[ .,]","",v[1])+("."+v[2] if v[2] else ""))
    return d if d>0 else None

def observation(url,ident,title,price,currency,r,stamp,proof,promo=False,mode=None):
    title=redact_title(title)
    if not title:raise ValueError("Empty card title")
    material=dict(title=title,category_hint=r["scope"]["category"])
    if price is not None:material.update(price=str(price),currency=currency)
    return dict(url=url,listing_id=ident,identity_proof="native card link and title" if ident else None,
        retrieved_utc=stamp,observed_utc=None,evidence=proof,material=material,
        source_sale_mode=mode,source_promoted=promo)

def finish(rows,r,proof,stats):
    by={};duplicates=0;conflicts=set();promotion=set()
    for x in rows:
        k=di.identity(x["url"],x["listing_id"],x["identity_proof"])["key"]
        if x["source_promoted"]:promotion.add(k)
        if k in by:
            duplicates+=1
            if by[k]["material"]!=x["material"] or by[k]["source_sale_mode"]!=x["source_sale_mode"]:
                conflicts.add(k)
        else:by[k]=x
    for k in conflicts:
        # Keep unresolved identity, but never use a conflicting ask.
        by[k]["material"].pop("price",None);by[k]["material"].pop("currency",None)
    out=list(by.values())
    stats.update(parsed=len(out),duplicates=duplicates,conflicts=len(conflicts),priced=sum("price" in x["material"] for x in out),
        unpriced=sum("price" not in x["material"] for x in out),marked_promoted=len(promotion),ordering_qualified=False)
    return dict(scope=r["scope"],request_cursor=None,next_cursor=None,exhausted=False,status="partial",
        proof=proof,observations=out,promoted_keys=[k for k in by if k in promotion]),stats
