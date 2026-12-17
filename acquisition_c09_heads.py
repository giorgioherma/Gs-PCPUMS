"""C09 parsers grounded in aggregate current-head evidence; no network or activation."""
import json,re
from decimal import Decimal
from urllib.parse import urljoin,urlsplit
from acquisition_text import redact_title
from eu_sources import profile
import discovery_index as di

SOURCES={
 "lajumate":("https://lajumate.ro/anunturi/electronice-si-electrocasnice/componente-laptop-pc",r"/ad/[^/]+-(\d+)","mixed-computers"),
 "okazii":("https://www.okazii.ro/componente-computere/placa-video/",r"/[^/]+-a(\d+)","gpu"),
 "vendora":("https://vendora.gr/browse/qrzg1v/ipologistes-tablets-ektipotes-periferiaka-exartimata-axesouar.html",r"/items/([a-z0-9]+)/[^/]+\.html","mixed-computers"),
}
def route(source):
    entry,_,category=SOURCES[source];p=profile(source);host=urlsplit(entry).netloc
    if p["method_hold"] or entry not in {x["url"] for x in p["search_references"]}:raise ValueError("Held or changed route")
    return dict(source_id=source,entry=entry,host=host,scope=dict(source=host,query=entry,category=category,filters={},sort="native head; original publication unqualified"),config=dict(mode="newest_overlap",start_from_head=True,qualified=False,proof="C09 bounded structural receipt, no operational ordering proof"))
def native(href,r):
    u=urlsplit(urljoin(r["entry"],href or ""));m=re.fullmatch(SOURCES[r["source_id"]][1],u.path)
    if u.scheme!="https" or u.netloc!=r["host"] or u.query or u.fragment or not m:raise ValueError("Not native identity")
    return u.geturl(),m[1]
def cl(t):return 'contains(concat(" ",normalize-space(@class)," ")," '+t+' ")'
def txt(n):return " ".join(n.text_content().split())
def visible(n):return not n.xpath('ancestor-or-self::*[@hidden or @aria-hidden="true"] | .//*[@hidden or @aria-hidden="true"]')
def amount(raw):
    m=re.fullmatch(r"(\d+|\d{1,3}(?:\.\d{3})+)(?:,(\d{1,2}))?\s*(lei|RON|€|EUR)"," ".join(raw.split()),re.I)
    if not m:return None
    d=Decimal(m[1].replace(".","")+("." + m[2] if m[2] else ""))
    cur="RON" if m[3].casefold() in ("lei","ron") else "EUR"
    return (d,cur) if d>0 else None
def one_price(nodes):
    if len(nodes)!=1 or not visible(nodes[0]) or nodes[0].xpath('.//del|.//s|.//strike'):return None
    return amount(txt(nodes[0]))
def data_amount(v,c):
    if isinstance(v,bool) or not isinstance(v,(str,int,float)) or not isinstance(c,str):return None
    if not re.fullmatch(r"\d+(?:\.\d{1,2})?",str(v)):return None
    cur={"RON":"RON","LEI":"RON","EUR":"EUR","€":"EUR"}.get(c.upper())
    n=Decimal(str(v))
    return (n,cur) if cur and n>0 else None
def hydration(dom):
    out={}
    tags=dom.xpath('//script[@id="__NEXT_DATA__"]')
    if len(tags)!=1:return out
    try:p=json.loads(tags[0].text or "")["props"]["pageProps"]
    except (ValueError,TypeError,KeyError):return out
    for name in ("adsServer","premiumAdsServer"):
        values=p.get(name,[])
        if not isinstance(values,list):continue
        for item in values:
            if not isinstance(item,dict):continue
            i=str(item.get("id",""))
            if not i.isdigit():continue
            # Retain only necessary fields, never contact or user payloads.
            out.setdefault(i,[]).append((item.get("title"),data_amount(item.get("price"),item.get("currency")),name=="premiumAdsServer"))
    return out
def card_native(card,r):
    links=set()
    for a in card.xpath("descendant-or-self::a[@href]"):
        try:links.add(native(a.get("href"),r))
        except ValueError:pass
    if len(links)!=1:raise ValueError("Ambiguous native card")
    return next(iter(links))
def extract(body,r,stamp,proof):
    from lxml import html
    dom=html.fromstring(body);source=r["source_id"];data=hydration(dom) if source=="lajumate" else {}
    if source=="lajumate":
        cards=dom.xpath('//a[@href and '+cl("p-3")+' and '+cl("rounded-sm")+' and '+cl("col-span-1")+']')
    elif source=="okazii":
        cards=dom.xpath('//div['+cl("lising-old-li")+' and not(ancestor::*['+cl("carousel-slide")+'])]')
    else:
        cards=dom.xpath('//div['+cl("grid-items-col")+']/a[@href and '+cl("card-product")+']')
    rows={};conflicts=set();promo=set();bad=duplicates=corroborated=0
    for card in cards:
        try:
            url,i=card_native(card,r)
            if source=="lajumate":
                titles=card.xpath('.//h2')
                pn=card.xpath('.//div['+cl("font-bold")+' and '+cl("text-neutral-950")+' and '+cl("truncate")+']')
            elif source=="okazii":
                titles=card.xpath('.//div['+cl("item-title")+']//a[@href]')
                if len(titles)==1 and native(titles[0].get("href"),r)!=(url,i):raise ValueError("Unbound title")
                pn=card.xpath('.//div['+cl("fixed-price")+']/div['+cl("main-cost")+' and @title="Pret Fix"]/span['+cl("prSup")+']')
            else:
                titles=card.xpath('.//p['+cl("title")+']')
                pn=card.xpath('.//span['+cl("label-l")+' and '+cl("tc-petrol-800")+']')
            if len(titles)!=1 or not visible(titles[0]):raise ValueError("Unbound title")
            title=redact_title(txt(titles[0]))
            if not title:raise ValueError("Empty title")
            price=None;promoted=False
            if source=="lajumate":
                items=data.get(i,[])
                bound=len(items)==1 and isinstance(items[0][0],str) and redact_title(items[0][0])==title
                if bound:
                    promoted=items[0][2]
                    p=one_price(pn)
                    if p and p==items[0][1]:price=p;corroborated+=1
                else:raise ValueError("No unique hydrated title match")
            elif source=="vendora":
                # Both observed price renditions must agree. Old/discounted price semantics
                # unresolved when they differ or only one is numeric.
                p=one_price(pn);q=one_price(card.xpath('.//p['+cl("subtitle")+']'))
                if p and p==q:price=p;corroborated+=1
            elif source=="okazii":
                price=one_price(pn)
            mat=dict(title=title,category_hint=r["scope"]["category"])
            if price:mat.update(price=str(price[0]),currency=price[1])
            row=dict(url=url,listing_id=i,identity_proof="native detail path with scoped card title",retrieved_utc=stamp,observed_utc=None,evidence=proof+"#"+i,material=mat)
            if i in conflicts:duplicates+=1;continue
            if i in rows:
                duplicates+=1
                if rows[i]["material"]!=mat or rows[i]["url"]!=url:conflicts.add(i);del rows[i]
            else:rows[i]=row
            if promoted:promo.add(i)
        except (ValueError,TypeError,AttributeError):bad+=1
    selected=list(rows.values())
    keys=[di.identity(x["url"],x["listing_id"],x["identity_proof"])["key"] for x in selected if x["listing_id"] in promo]
    return dict(scope=r["scope"],request_cursor=None,next_cursor=None,exhausted=False,status="partial",proof=proof,observations=selected,promoted_keys=keys),dict(cards=len(cards),parsed=len(selected),rejected=bad,duplicates=duplicates,conflicts=len(conflicts),priced=sum("price" in x["material"] for x in selected),corroborated_prices=corroborated,marked_promoted=len(keys),ordering_qualified=False)
