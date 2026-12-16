"""Conservative source-specific bindings for CustoJusto, DoneDeal and Oglasnik."""
import json,re
from decimal import Decimal
from urllib.parse import urljoin,urlsplit,urlunsplit
import discovery_index as di
from acquisition_text import redact_title
from acquisition_benelux import cls,text
from eu_sources import profile

SOURCES={
    "custojusto":("www.custojusto.pt",r"^/[^/]+/informatica/[^/]+/[^/]+-(\d+)/?$",1,"mixed-computers"),
    "donedeal":("www.donedeal.ie",r"^/pc-for-sale/[^/]+/(\d+)/?$",0,"mixed-computers"),
    "oglasnik":("oglasnik.hr",r"^/[^/]+/[^/]+-oglas-(\d+)/?$",0,"misc-components"),
}

def route(source):
    host,pattern,index,category=SOURCES[source]
    p=profile(source)
    if p["method_hold"]:raise ValueError("Restricted route")
    url=p["search_references"][index]["url"]
    if urlsplit(url).netloc!=host:raise ValueError("Route changed")
    return dict(source_id=source,entry=url,host=host,scope=dict(source=host,query=url,category=category,
        filters={},sort="native head; newest unqualified"),config=dict(mode="newest_overlap",start_from_head=True,
        qualified=False,proof="Current public HTML/hydration bound to native offer links; chronological proof pending"))

def identity(value,r):
    if not isinstance(value,str):raise ValueError("Missing native URL")
    u=urlsplit(urljoin(r["entry"],value));m=re.fullmatch(SOURCES[r["source_id"]][1],u.path)
    if u.scheme!="https" or u.netloc!=r["host"] or not m:raise ValueError("Foreign or invalid listing URL")
    return urlunsplit((u.scheme,u.netloc,u.path,u.query,"")),m[1]

def amount(value,source):
    s=" ".join(value.split())
    if source=="donedeal":
        m=re.fullmatch(r"€\s*(\d+|\d{1,3}(?:,\d{3})+)(?:\.(\d{1,2}))?",s)
        sep=","
    elif source=="oglasnik":
        m=re.fullmatch(r"(\d+|\d{1,3}(?:\.\d{3})+|\d{1,3}(?: \d{3})+)(?:,(\d{1,2}))?\s*(?:€|EUR)",s,re.I)
        sep="."
    else:
        m=re.fullmatch(r"(\d+|\d{1,3}(?: \d{3})+)(?:,(\d{1,2}))?\s*€",s)
        sep=" "
    if not m:return None
    d=Decimal(m[1].replace(sep,"").replace(" ","")+("."+m[2] if m[2] else ""))
    return d if d>0 else None

def structured_amount(v):
    if isinstance(v,bool) or not isinstance(v,(str,int,float,Decimal)):return None
    if not re.fullmatch(r"\d+(?:\.\d{1,2})?",str(v)):return None
    d=Decimal(str(v))
    return d if d>0 else None

def one_listing_block(a,ident,r):
    block=a
    for n in list(a.iterancestors())[:7]:
        ids=set()
        for link in n.xpath(".//a[@href]"):
            try:ids.add(identity(link.get("href"),r)[1])
            except ValueError:pass
        if ids!={ident}:break
        block=n
    return block

def extract(body,r,stamp,proof):
    from lxml import html
    dom=html.fromstring(body);source=r["source_id"]
    linked={};bad=0;conflicts=set();duplicates=0;price_fields=0;price_agreements=0;price_conflicts=0;unbound=0
    promotion=set();price_shapes={};hidden_cards=0;structured_rows=0
    for a in dom.xpath("//a[@href]"):
        try:url,ident=identity(a.get("href"),r)
        except ValueError:continue
        if source=="custojusto":
            titles=a.xpath(".//h2")
            if len(titles)!=1:continue
            block=one_listing_block(a,ident,r);pn=block.xpath(".//h5")
            title=text(titles[0])
        elif source=="donedeal":
            if "SearchCard-styled__StretchedLink-sc-f3d589c7-5" not in (a.get("class") or "").split():continue
            titles=a.xpath('ancestor::h3[contains(concat(" ",normalize-space(@class)," ")," SearchCard-styled__Title-sc-f3d589c7-6 ")]')
            if len(titles)!=1:continue
            block=one_listing_block(a,ident,r);pn=cls(block,"Price-styled__Price-sc-a8cc31d3-3")
            title=text(titles[0])
        else:
            if "short-ad-product-hover" not in (a.get("class") or "").split():continue
            titles=a.xpath(".//h3")
            if len(titles)!=1:continue
            title=text(titles[0])
            pn=a.xpath('.//p[contains(concat(" ",normalize-space(@class)," ")," text-xl ") and contains(concat(" ",normalize-space(@class)," ")," font-bold ")]')
            hidden_cards+=int(bool(a.xpath("ancestor::*[@hidden]")))
        title=redact_title(title)
        if not title:bad+=1;continue
        price_fields+=int(len(pn)==1)
        raw=text(pn[0]) if len(pn)==1 else ""
        val=amount(raw,source)
        if raw and not val:
            shape=re.sub(r"\d","9",raw) if re.fullmatch(r"[\d\s.,€EUR]+",raw,re.I) else "other/nonfixed"
            price_shapes[shape]=price_shapes.get(shape,0)+1
        data=(url,title,val)
        if ident in linked:
            duplicates+=1
            if linked[ident][1:]!=data[1:]:conflicts.add(ident)
        else:linked[ident]=data
    bound={}
    if source!="oglasnik":
        scripts=dom.xpath('//script[@id="__NEXT_DATA__"]')
        if len(scripts)!=1:raise ValueError("Missing unique hydration data")
        try:
            pp=json.loads(scripts[0].text)["props"]["pageProps"]
            arrays=[(pp["listItems"],False)] if source=="custojusto" else [(pp["ads"],False),(pp.get("spotlights",[]),True)]
        except (KeyError,TypeError,ValueError) as e:raise ValueError("Hydration shape changed") from e
        for array,promo in arrays:
            if not isinstance(array,list):raise ValueError("Listing array changed")
            structured_rows+=len(array)
            for x in array:
                if not isinstance(x,dict):bad+=1;continue
                try:
                    url,ident=identity(x.get("url") if source=="custojusto" else x.get("relativeUrl"),r)
                    rawid=x.get("listID" if source=="custojusto" else "id")
                    if not isinstance(rawid,(str,int)) or isinstance(rawid,bool) or str(rawid)!=ident:raise ValueError("ID mismatch")
                    title=redact_title(x["title"])
                except (ValueError,TypeError,AttributeError,KeyError):bad+=1;continue
                if ident not in linked:unbound+=1;continue
                if ident in conflicts:continue
                _,vt,vp=linked[ident]
                if not title or title.casefold()!=vt.casefold():bad+=1;continue
                if source=="custojusto":sp=structured_amount(x.get("price"))
                else:
                    pi=x.get("priceInfo")
                    sp=structured_amount(pi.get("priceInEuro")) if isinstance(pi,dict) and pi.get("priceOnRequest") is False else None
                if vp is not None and sp is not None:
                    if vp==sp:price_agreements+=1
                    else:price_conflicts+=1
                val=vp if vp is not None and vp==sp else None
                if promo:promotion.add(ident)
                data=(linked[ident][0],title,val)
                if ident in bound and bound[ident][1:]!=data[1:]:conflicts.add(ident)
                else:bound[ident]=data
    else:bound=linked
    rows=[]
    for ident,(url,title,val) in bound.items():
        if ident in conflicts:continue
        material=dict(title=title,category_hint=r["scope"]["category"])
        if val is not None:material.update(price=str(val),currency="EUR")
        rows.append(dict(url=url,listing_id=ident,identity_proof="public native link and card title"+(" with hydration ID match" if source!="oglasnik" else ""),
            retrieved_utc=stamp,observed_utc=None,evidence=proof+"#"+ident,material=material))
    promo=[di.identity(x["url"],x["listing_id"],x["identity_proof"])["key"] for x in rows if x["listing_id"] in promotion]
    return dict(scope=r["scope"],request_cursor=None,next_cursor=None,exhausted=False,status="partial",proof=proof,observations=rows,promoted_keys=promo),dict(
        linked=len(linked),structured_rows=structured_rows,parsed=len(rows),rejected=bad,duplicates=duplicates,
        conflicts=len(conflicts),unbound=unbound,price_fields=price_fields,priced=sum("price" in x["material"] for x in rows),
        price_agreements=price_agreements,price_conflicts=price_conflicts,price_shapes=price_shapes,marked_promoted=len(promo),
        hidden_server_cards=hidden_cards,ordering_qualified=False)
