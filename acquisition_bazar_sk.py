"""Bazar.sk Windows-observed card boundaries; disabled diagnostic adapter."""
import re
from decimal import Decimal
from urllib.parse import urljoin,urlsplit,urlunsplit
from acquisition_benelux import cls,text
from acquisition_text import redact_title
from eu_sources import profile

HOST="pocitace.bazar.sk"

def route(category="components"):
    if category not in ("components","desktop"):raise ValueError("Unsupported Bazar.sk scope")
    p=profile("bazar-sk")
    if p["method_hold"]:raise ValueError("Restricted route")
    entry=next(x["url"] for x in p["search_references"] if x["label"]==("components sale" if category=="components" else "desktop sale"))
    expected="https://pocitace.bazar.sk/"+("pc-komponenty" if category=="components" else "pc-zostavy")+"/predaj/"
    if entry!=expected:raise ValueError("Changed route")
    return dict(source_id="bazar-sk",entry=entry,host=HOST,
        scope=dict(source=HOST,query=entry,category="misc-components" if category=="components" else "desktop",filters={},sort="native head; ordering unqualified"),
        config=dict(mode="newest_overlap",start_from_head=True,qualified=False,
                    proof="Windows-local card shapes 2026-12-16; native detail ID previously matched displayed number"))

def native(href,r):
    u=urlsplit(urljoin(r["entry"],href or ""))
    m=re.fullmatch(r"/([0-9]+)-[^/]+/",u.path)
    if u.scheme!="https" or u.netloc!=HOST or not m or u.query:raise ValueError("Not native ad")
    return urlunsplit((u.scheme,u.netloc,u.path,u.query,"")),m[1]

def fixed_price(raw):
    m=re.fullmatch(r"(\d+|\d{1,3}(?: \d{3})+)(?:,([0-9]{1,2}))?\s*(?:€|EUR)", " ".join(raw.split()),re.I)
    if not m:return None
    d=Decimal(m[1].replace(" ","")+("."+m[2] if m[2] else ""))
    # Previously observed EUR 1 placeholder; keep ambiguous asks unknown.
    return str(d) if d>1 else None

def extract(body,r,stamp,proof):
    from lxml import html
    dom=html.fromstring(body)
    cards=cls(dom,"hmr-card-desc")
    rows={};conflicts=set();bad=0;duplicates=0;price_fields=0
    for card in cards:
        try:
            titles=[n for n in cls(card,"offer-title") if n.tag=="h2" and "title" in n.get("class","").split()]
            if len(titles)!=1:raise ValueError("Missing unique title")
            title=redact_title(text(titles[0]))
            if not title:raise ValueError("Empty title")
            # All native links inside the description must identify one ad.
            links=[]
            for a in card.xpath(".//a[@href]"):
                try:links.append(native(a.get("href"),r))
                except ValueError:continue
            if len({i for _,i in links})!=1:raise ValueError("Unbound or conflicting ID")
            url,ident=links[0]
            mat=dict(title=title,category_hint=r["scope"]["category"],price_admission="withheld")
            prices=[n for n in cls(card,"price") if n.tag=="div"]
            price_fields+=int(len(prices)==1)
            if len(prices)==1:
                amount=fixed_price(text(prices[0]))
                if amount:mat.update(price=amount,currency="EUR",price_admission="corroborated")
            if ident in conflicts:duplicates+=1;continue
            if ident in rows:
                duplicates+=1
                if rows[ident]["material"]!=mat:
                    conflicts.add(ident);del rows[ident]
                continue
            rows[ident]=dict(url=url,listing_id=ident,identity_proof="Observed native detail ID and Windows card containment",
                retrieved_utc=stamp,observed_utc=None,evidence=proof+"#"+ident,material=mat)
        except (ValueError,TypeError,AttributeError,ArithmeticError):bad+=1
    data=list(rows.values())
    return dict(scope=r["scope"],request_cursor=None,next_cursor=None,exhausted=False,status="partial",
        proof=proof,observations=data,promoted_keys=[]),dict(cards=len(cards),parsed=len(data),rejected=bad,
        duplicates=duplicates,conflicts=len(conflicts),price_fields=price_fields,
        priced=sum("price" in x["material"] for x in data),ordering_qualified=False)
