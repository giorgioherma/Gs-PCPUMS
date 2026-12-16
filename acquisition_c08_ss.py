"""SS.com Latvian sale-only current-head adapter; URL identity until token scope is proven."""
import re
from decimal import Decimal
from urllib.parse import urljoin,urlsplit
from acquisition_text import redact_title
from eu_sources import profile

ENTRY="https://www.ss.com/lv/electronics/computers/completing-pc/today/sell/"
PATH=re.compile(r"/msg/lv/electronics/computers/(?:[^/]+/)+[a-z]+\.html")

def route():
    p=profile("ss-com")
    if p["method_hold"] or p["newest_method"]["recent_window_url"]!=ENTRY:
        raise ValueError("Unverified or restricted route")
    return dict(source_id="ss-com",entry=ENTRY,host="www.ss.com",
        scope=dict(source="www.ss.com",query=ENTRY,category="misc-components",filters={"sale_only":True},sort="today sale scope; publication order unqualified"),
        config=dict(mode="newest_overlap",start_from_head=True,qualified=False,proof="C08 structural receipt: td.msg2 a.am and final td.msga2-o.pp6; chronology unverified"))

def native(href,r):
    u=urlsplit(urljoin(r["entry"],href or ""))
    if u.scheme!="https" or u.netloc!=r["host"] or u.query or u.fragment or not PATH.fullmatch(u.path):
        raise ValueError("Not a native scoped listing")
    return u.geturl()

def amount(raw):
    m=re.fullmatch(r"(\d+|\d{1,3}(?:,\d{3})+)(?:\.(\d{1,2}))?\s*€"," ".join(raw.split()))
    if not m:return None
    d=Decimal(m[1].replace(",","")+("." + m[2] if m[2] else ""))
    return str(d) if d>0 else None

def cls(token):
    return 'contains(concat(" ",normalize-space(@class)," ")," '+token+' ")'

def hidden(node):
    return bool(node.xpath('ancestor-or-self::*[@hidden or @aria-hidden="true"] | .//*[@hidden or @aria-hidden="true"]'))

def txt(node):
    return " ".join(node.text_content().split())

def extract(body,r,stamp,proof):
    from lxml import html
    dom=html.fromstring(body)
    groups=dom.xpath('//tr[td['+cls("msg2")+']//a['+cls("am")+' and @href]]')
    rows={};conflicts=set();duplicates=rejected=price_fields=0
    for card in groups:
        try:
            titles=card.xpath('./td['+cls("msg2")+']//a['+cls("am")+' and @href]')
            if len(titles)!=1 or hidden(titles[0]):raise ValueError("Unbound title")
            a=titles[0];url=native(a.get("href"),r)
            links=set()
            for other in card.xpath('.//a[@href]'):
                try:links.add(native(other.get("href"),r))
                except ValueError:pass
            if links!={url}:raise ValueError("Ambiguous native card")
            title=redact_title(txt(a))
            if not title:raise ValueError("Empty title")
            mat=dict(title=title,category_hint=r["scope"]["category"])
            pn=card.xpath('./td['+cls("msga2-o")+' and '+cls("pp6")+']')
            if len(pn)==1 and pn[0] is card.xpath("./td")[-1] and not hidden(pn[0]) and not pn[0].xpath('.//del|.//s|.//strike'):
                price_fields+=1
                val=amount(txt(pn[0]))
                if val and not re.search(r"^(?:pērku|meklēju|ремонт|куплю)(?:\s|[:!,-]|$)",title,re.I):
                    mat.update(price=val,currency="EUR")
            row=dict(url=url,listing_id=None,identity_proof=None,retrieved_utc=stamp,observed_utc=None,evidence=proof,material=mat)
            if url in conflicts:duplicates+=1;continue
            if url in rows:
                duplicates+=1
                if rows[url]["material"]!=mat:conflicts.add(url);del rows[url]
            else:rows[url]=row
        except (ValueError,TypeError,AttributeError):rejected+=1
    selected=list(rows.values())
    return dict(scope=r["scope"],request_cursor=None,next_cursor=None,exhausted=False,status="partial",proof=proof,observations=selected,promoted_keys=[]),dict(cards=len(groups),parsed=len(selected),rejected=rejected,duplicates=duplicates,conflicts=len(conflicts),price_fields=price_fields,priced=sum("price" in x["material"] for x in selected),ordering_qualified=False,identity_mode="url_only")
